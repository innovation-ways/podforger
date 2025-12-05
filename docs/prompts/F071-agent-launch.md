# F071 Agent Launch Prompts

**Feature**: NextAuth Authentication Cleanup - Remove Legacy FastAPI-Users
**Workflow**: Workflow A - Full Pipeline
**Priority**: CRITICAL (Security - Dual Authentication Attack Surface)

---

## Overview

This document contains the actual prompts to launch AI agents for implementing the NextAuth authentication cleanup. Execute these in sequence.

**Execution Order**:
1. Backend Implementation Agent
2. Frontend Implementation Agent
3. Code Review Agent
4. Fixer Agent (if review fails)

---

## Pre-Launch Checklist

Before launching any agent:

- [ ] Read and understand the design document: `docs/design/DD-F071-NextAuth-Cleanup.md`
- [ ] Verify backend Docker containers are running
- [ ] Verify database is accessible
- [ ] Verify frontend dev server can start
- [ ] Create feature branch: `git checkout -b feature/F071-nextauth-cleanup`

---

## Agent 1: Backend Implementation

### Launch Prompt

Copy and paste this prompt to launch the Backend Implementation Agent:

```
You are an AI Backend Developer Agent implementing the backend component of the NextAuth authentication cleanup for PodForger (Feature F071).

## Your Task
Remove all legacy FastAPI-Users authentication code and implement pure NextAuth.js cookie-based authentication. This eliminates the dual authentication pathway that increases the attack surface.

## MANDATORY: Read These Documents First
Before writing ANY code, read these documents completely:
1. Design Document: docs/design/DD-F071-NextAuth-Cleanup.md
2. Implementation Prompt: docs/prompts/F071-backend-implementation-prompt.md
3. Current Auth Dependencies: backend/app/api/dependencies.py
4. Current User Routes: backend/app/api/routes/users.py
5. Current Permissions: backend/app/auth/permissions.py
6. CLAUDE.md for project conventions

## Implementation Requirements
Follow TDD (RED-GREEN-REFACTOR) for all code:
1. Write failing tests FIRST
2. Write minimal code to pass
3. Refactor while keeping tests green

## Key Deliverables (Phases 1-3, 5)

### Phase 1: Migrate users.py (13 endpoints)
- Replace `current_active_user` import with `get_current_user`
- Add `Request` parameter to all endpoints
- Replace all `Depends(current_active_user)` with `Depends(get_current_user)`
- Remove FastAPI-Users router inclusion (lines 588-590)

### Phase 2: Update permissions.py
- Replace `current_active_user` with `get_current_user` in `require_admin`
- Replace `current_active_user` with `get_current_user` in `require_podcast_access`

### Phase 3: Remove Bearer Token Fallback
- Simplify `get_current_user` to cookie-only authentication
- Remove Bearer token handling code
- Remove duplicate `get_current_user_nextauth` function

### Phase 5: Remove FastAPI-Users Code
- Delete backend/app/auth/backend.py
- Delete backend/app/auth/dependencies.py
- Update backend/app/auth/__init__.py (remove exports)
- KEEP /auth/jwt/login endpoint (needed by NextAuth)

## Success Criteria
- All tests pass
- Coverage >= 80%
- No `current_active_user` imports in codebase
- No Bearer token handling in `get_current_user`
- ruff check and mypy pass

## Output
When complete, generate an implementation report at:
docs/reports/F071-backend-implementation-report.md

Include:
- Files created/modified/deleted
- Test results with coverage
- Security verification (no Bearer, no current_active_user)
- Any blockers or decisions made

Begin by reading the design document, then proceed with TDD implementation.
```

### Expected Duration
- **Estimated**: 4-6 hours
- **Key Milestone**: All backend tests passing, no Bearer token fallback

---

## Agent 2: Frontend Implementation

### Launch Prompt

Copy and paste this prompt to launch the Frontend Implementation Agent:

```
You are an AI Frontend Developer Agent implementing the frontend component of the NextAuth authentication cleanup for PodForger (Feature F071).

## Your Task
Create an API proxy for the admin panel, remove Bearer token logic, remove accessToken from session, and implement admin user redirect logic.

## MANDATORY: Read These Documents First
Before writing ANY code, read these documents completely:
1. Design Document: docs/design/DD-F071-NextAuth-Cleanup.md (Sections 3.2, 4.4, 4.6, 5)
2. Implementation Prompt: docs/prompts/F071-frontend-implementation-prompt.md
3. Current Auth Provider: frontend/src/admin/authProvider.ts
4. Current Data Provider: frontend/src/admin/dataProvider.ts
5. NextAuth Config: frontend/app/api/auth/[...nextauth]/route.ts
6. CLAUDE.md for project conventions

## Prerequisites
- Backend F071 implementation MUST be complete
- Verify backend is running and cookie auth works

## Key Deliverables (Phases 4, 6)

### Phase 4: Admin API Proxy
1. Create frontend/app/api/admin/[...path]/route.ts
   - Validate NextAuth session
   - Check admin role
   - Forward requests to FastAPI with cookies

2. Update frontend/src/admin/dataProvider.ts
   - Change apiUrl to '/api' (proxy URL)
   - Remove Bearer token logic
   - Keep credentials: 'include'

3. Update frontend/src/admin/authProvider.ts
   - Remove getAuthHeaders function
   - Remove /api/v1/users/me fetch
   - Simplify to session-only validation

### Phase 6: Remove accessToken from Session
1. Update NextAuth callbacks
   - Remove accessToken from jwt callback
   - Remove accessToken from session callback

2. Update TypeScript types
   - Remove accessToken from Session interface
   - Remove accessToken from JWT interface

3. Update sign-in page for admin redirect
   - Admin users → /admin
   - Regular users → /dashboard

## Security Verification
After implementation, run:
```bash
grep -rn "accessToken" frontend/src/
grep -rn "Bearer" frontend/src/admin/
```
Both MUST return ZERO results.

## Success Criteria
- All E2E tests pass
- All unit tests pass
- No accessToken in session
- No Bearer tokens in admin requests
- npm run type-check passes
- npm run lint passes

## Output
When complete, generate an implementation report at:
docs/reports/F071-frontend-implementation-report.md

Include:
- Files created/modified
- Test results
- Security verification results
- Any blockers or decisions made

Begin by reading the design document, then proceed with implementation.
```

### Expected Duration
- **Estimated**: 3-5 hours
- **Key Milestone**: Admin panel working via proxy, no Bearer tokens

---

## Agent 3: Code Review

### Launch Prompt

Copy and paste this prompt to launch the Code Review Agent:

```
You are an AI Code Reviewer Agent reviewing the NextAuth authentication cleanup implementation for PodForger (Feature F071).

## Your Task
Verify that the implementation correctly removes all legacy FastAPI-Users authentication and implements pure NextAuth.js cookie-based authentication.

## MANDATORY: Read These Documents First
1. Design Document: docs/design/DD-F071-NextAuth-Cleanup.md
2. Review Prompt: docs/prompts/F071-review-prompt.md
3. Implementation Reports:
   - docs/reports/F071-backend-implementation-report.md
   - docs/reports/F071-frontend-implementation-report.md

## Critical Security Checks (All MUST Pass)

### 1. Bearer Token Removal
```bash
grep -n "Bearer" backend/app/api/dependencies.py
grep -rn "current_active_user" backend/app/api/
grep -n "Bearer" frontend/src/admin/authProvider.ts
grep -rn "accessToken" frontend/src/
```
ALL must return ZERO results (or only comments).

### 2. Cookie Authentication Verification
```bash
grep -n "get_session_cookie" backend/app/api/dependencies.py
```
MUST find cookie extraction in get_current_user.

### 3. FastAPI-Users Removal
```bash
ls backend/app/auth/backend.py 2>/dev/null
ls backend/app/auth/dependencies.py 2>/dev/null
```
Files MUST NOT exist.

### 4. Admin Proxy Verification
```bash
ls frontend/app/api/admin/\[...path\]/route.ts
grep -n "apiUrl" frontend/src/admin/dataProvider.ts
```
Proxy file MUST exist, apiUrl MUST be '/api'.

## Review Checklist
Follow the complete checklist in docs/prompts/F071-review-prompt.md:
- Security verification (CRITICAL)
- API endpoint migration verification (HIGH)
- TDD compliance verification (CRITICAL)
- Code quality verification (HIGH)

## Decision Criteria
PASS: Zero CRITICAL issues, Zero HIGH issues
FAIL: Any CRITICAL or HIGH issue found

## Output
Generate a code review report at:
docs/reports/F071-code-review-report.md

Use the template in the review prompt document. Include:
- Security verification results with evidence
- Issue list by severity
- Pass/Fail decision
- Required fixes (if FAIL)

Begin by reading the implementation reports, then perform systematic review.
```

### Expected Duration
- **Estimated**: 2-3 hours
- **Key Milestone**: PASS decision or clear list of required fixes

---

## Agent 4: Fixer Agent (If Review Fails)

### Launch Prompt

Only launch this agent if the Code Review Agent returns FAIL:

```
You are an AI Fixer Agent resolving code review issues for the NextAuth authentication cleanup (Feature F071).

## Your Task
Fix all CRITICAL and HIGH issues identified in the code review report.

## MANDATORY: Read These Documents First
1. Code Review Report: docs/reports/F071-code-review-report.md
2. Design Document: docs/design/DD-F071-NextAuth-Cleanup.md
3. Backend Implementation Prompt: docs/prompts/F071-backend-implementation-prompt.md
4. Frontend Implementation Prompt: docs/prompts/F071-frontend-implementation-prompt.md

## Issues to Fix
[The code review report lists specific issues with file locations and details]

## Requirements
1. Fix each CRITICAL issue first
2. Fix each HIGH issue second
3. Maintain test coverage (don't break existing tests)
4. Run all tests after each fix
5. Document fixes made

## Verification After Each Fix
- Backend: pytest with coverage
- Frontend: npm run test, npm run type-check
- Security: Run verification commands from review prompt

## Output
After fixing all issues:
1. Update implementation reports with fixes made
2. Note which issues were resolved
3. Request new code review

Begin by reading the code review report and understanding each issue.
```

### Expected Duration
- **Estimated**: 2-4 hours (depends on issues)
- **Key Milestone**: All issues resolved, ready for re-review

---

## Post-Implementation Steps

After successful code review (PASS):

### 1. Manual Testing Checklist

- [ ] Login with email/password (regular user)
- [ ] Verify redirect to /dashboard
- [ ] Login with email/password (admin user)
- [ ] Verify redirect to /admin
- [ ] Test admin panel operations (list, create, update, delete)
- [ ] Verify no Bearer tokens in Network tab
- [ ] Verify session cookie is httpOnly (DevTools → Application → Cookies)
- [ ] Test logout clears session
- [ ] Test /api/v1/users/me with Bearer token fails (401)
- [ ] Test /api/v1/users/me with cookie succeeds

### 2. Create Pull Request

```bash
git add .
git commit -m "feat(F071): Remove legacy FastAPI-Users authentication

BREAKING CHANGE: Bearer token authentication no longer supported.

Security:
- Remove all Bearer token fallback in get_current_user
- Remove current_active_user dependency from users.py (13 endpoints)
- Remove current_active_user from permissions.py (require_admin)
- Delete FastAPI-Users auth backend and dependencies
- Remove accessToken from NextAuth session

Admin Panel:
- Add API proxy for admin requests (cookie forwarding)
- Remove Bearer token from data/auth providers
- Add role-based redirect (admin → /admin)

Migration:
- All API clients must now use cookie authentication
- Admin panel routes through Next.js API proxy

Closes #[issue-number]

🤖 Generated with Claude Code"

git push -u origin feature/F071-nextauth-cleanup

# Create PR
gh pr create --title "feat(F071): Remove Legacy FastAPI-Users Authentication" --body "$(cat <<'EOF'
## Summary
- Remove all Bearer token authentication fallback
- Implement pure NextAuth.js cookie-based authentication
- Create admin panel API proxy
- Remove accessToken from session

## Security Impact
- **Before**: Dual authentication pathways (cookies + Bearer tokens)
- **After**: Single authentication via httpOnly cookies only

## Breaking Changes
- ⚠️ Bearer token authentication no longer works
- ⚠️ API clients must use cookie authentication
- ⚠️ Admin panel uses API proxy (not direct backend)

## Files Changed

### Backend
- `backend/app/api/routes/users.py` - 13 endpoints migrated
- `backend/app/auth/permissions.py` - Updated to use get_current_user
- `backend/app/api/dependencies.py` - Removed Bearer fallback
- `backend/app/auth/backend.py` - DELETED
- `backend/app/auth/dependencies.py` - DELETED
- `backend/app/auth/__init__.py` - Cleaned

### Frontend
- `frontend/app/api/admin/[...path]/route.ts` - NEW (API proxy)
- `frontend/src/admin/dataProvider.ts` - Removed Bearer token
- `frontend/src/admin/authProvider.ts` - Simplified auth
- `frontend/app/api/auth/[...nextauth]/route.ts` - Removed accessToken

## Test Coverage
- Backend: ≥80%
- Frontend E2E: All passing

## Test Plan
- [ ] Verify Bearer token auth fails (401)
- [ ] Verify cookie auth works
- [ ] Test admin panel via proxy
- [ ] Test admin redirect after login
- [ ] Verify no accessToken in session

🤖 Generated with Claude Code
EOF
)"
```

---

## Environment Variables Required

No new environment variables required. Existing NextAuth configuration remains unchanged:

### Frontend (.env.local)
```bash
NEXTAUTH_URL=http://localhost:3000
NEXTAUTH_SECRET=<existing-secret>
NEXT_PUBLIC_API_URL=http://localhost:8000
```

### Backend (.env)
```bash
NEXTAUTH_SECRET=<same-as-frontend>
SECRET_KEY=<existing-secret>
```

---

## Troubleshooting

### "Cookie not found" errors
- Verify frontend and backend are on same origin or CORS configured
- Check cookie name: `podforger-session` (or `next-auth.session-token`)
- Verify `credentials: 'include'` in fetch calls

### "Admin access denied" errors
- Verify user has admin role in database
- Check NextAuth session includes role
- Verify API proxy checks role correctly

### "Import error: current_active_user"
- Search for remaining imports: `grep -rn "current_active_user" backend/`
- Update all imports to use `get_current_user`

### Admin panel shows no data
- Check browser Network tab for errors
- Verify proxy URL `/api/admin/*` is working
- Check backend logs for authentication errors

---

## Timeline Summary

| Phase | Agent | Duration | Output |
|-------|-------|----------|--------|
| 1 | Backend Implementation | 4-6 hours | Implementation Report |
| 2 | Frontend Implementation | 3-5 hours | Implementation Report |
| 3 | Code Review | 2-3 hours | Review Report |
| 4 | Fixer (if needed) | 2-4 hours | Updated Reports |
| 5 | Manual Testing | 1-2 hours | Verified |
| 6 | PR & Merge | 1 hour | Merged |

**Total Estimated**: 13-21 hours (2-3 days)

---

## Quick Reference

### Verification Commands (Run After Implementation)

```bash
# Backend: No Bearer token handling
grep -n "Bearer" backend/app/api/dependencies.py

# Backend: No current_active_user
grep -rn "current_active_user" backend/app/

# Frontend: No accessToken
grep -rn "accessToken" frontend/src/

# Frontend: No Bearer
grep -n "Bearer" frontend/src/admin/

# FastAPI-Users removed
ls backend/app/auth/backend.py backend/app/auth/dependencies.py

# Admin proxy exists
ls frontend/app/api/admin/\[...path\]/route.ts
```

All should return ZERO results (except last two which should fail/succeed appropriately).

---

**END OF AGENT LAUNCH DOCUMENT**
