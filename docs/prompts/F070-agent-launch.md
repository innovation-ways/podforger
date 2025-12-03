# F070 Agent Launch Prompts

**Feature**: NextAuth.js Migration
**Workflow**: Workflow A - Full Pipeline
**Priority**: CRITICAL (Blocking Production Launch)

---

## Overview

This document contains the actual prompts to launch AI agents for implementing the NextAuth.js migration. Execute these in sequence.

**Execution Order**:
1. Backend Implementation Agent
2. Frontend Implementation Agent
3. Code Review Agent
4. Fixer Agent (if review fails)

---

## Pre-Launch Checklist

Before launching any agent:

- [ ] Read and understand both design documents
- [ ] Verify backend Docker containers are running
- [ ] Verify database is accessible
- [ ] Create feature branch: `git checkout -b feature/F070-nextauth-migration`

---

## Agent 1: Backend Implementation

### Launch Prompt

Copy and paste this prompt to launch the Backend Implementation Agent:

```
You are an AI Backend Developer Agent implementing the backend component of the NextAuth.js migration for PodForger (Feature F070).

## Your Task
Replace the current JWT Authorization header authentication with httpOnly cookie-based session validation using NextAuth.js tokens.

## MANDATORY: Read These Documents First
Before writing ANY code, read these documents completely:
1. Design Document: docs/design/DD-F070-NextAuth-Migration-Backend.md
2. Implementation Prompt: docs/prompts/F070-backend-implementation-prompt.md
3. Current Auth: backend/app/auth/backend.py, backend/app/api/dependencies.py
4. Database Schema: docs/db_datamodel.md
5. CLAUDE.md for project conventions

## Implementation Requirements
Follow TDD (RED-GREEN-REFACTOR) for all code:
1. Write failing tests FIRST
2. Write minimal code to pass
3. Refactor while keeping tests green

## Key Deliverables
1. Alembic migration: Add google_id to users, create password_reset_tokens table
2. NextAuth.js token validator: backend/app/core/nextauth.py
3. Updated get_current_user dependency: Read JWT from cookie, not Authorization header
4. New endpoints: /api/v1/auth/oauth/google, forgot-password, reset-password
5. CORS update: allow_credentials=True
6. Unit tests with 85%+ coverage
7. Integration tests for all new endpoints

## Success Criteria
- All tests pass
- Migration upgrade/downgrade works
- No Authorization header validation (cookie only)
- Coverage >= 85%
- ruff check and mypy pass

## Output
When complete, generate an implementation report at:
docs/reports/F070-backend-implementation-report.md

Include:
- Files created/modified
- Test results
- Coverage report
- Migration verification
- Any blockers or decisions made

Begin by reading the design document, then proceed with TDD implementation.
```

### Expected Duration
- **Estimated**: 6-8 hours
- **Key Milestone**: All backend tests passing

---

## Agent 2: Frontend Implementation

### Launch Prompt

Copy and paste this prompt to launch the Frontend Implementation Agent:

```
You are an AI Frontend Developer Agent implementing NextAuth.js for the PodForger Next.js application (Feature F070).

## Your Task
Replace the current localStorage JWT authentication with NextAuth.js session-based authentication using httpOnly cookies. This eliminates XSS token theft vulnerabilities.

## MANDATORY: Read These Documents First
Before writing ANY code, read these documents completely:
1. Design Document: docs/design/DD-F070-NextAuth-Migration-Frontend.md
2. Implementation Prompt: docs/prompts/F070-frontend-implementation-prompt.md
3. Backend Design: docs/design/DD-F070-NextAuth-Migration-Backend.md
4. Current Auth: frontend/lib/hooks/useAuth.ts, frontend/lib/api/client.ts
5. CLAUDE.md for project conventions

## Implementation Requirements
Follow TDD for all code. The CRITICAL security requirement is:
- ZERO localStorage JWT access after implementation
- All auth via httpOnly cookies

## Key Deliverables
1. NextAuth.js route handler: frontend/app/api/auth/[...nextauth]/route.ts
2. SessionProvider wrapper: frontend/app/providers.tsx
3. Rewritten useAuth hook: Use useSession(), not localStorage
4. Rewritten API client: credentials: 'include', no Authorization header
5. Remove localStorage from ALL components (7+ files)
6. Custom auth pages: signin, signout, error, reset-password
7. Route protection middleware
8. TypeScript type declarations for NextAuth
9. Unit tests and E2E tests

## Security Verification
After implementation, run:
grep -r "localStorage" frontend/lib --include="*.ts" --include="*.tsx" | grep -i "token\|jwt\|access"

This MUST return ZERO results.

## Success Criteria
- All tests pass (unit + E2E)
- Zero localStorage JWT references
- Session cookie is httpOnly
- npm run type-check passes
- npm run lint passes

## Output
When complete, generate an implementation report at:
docs/reports/F070-frontend-implementation-report.md

Include:
- Files created/modified
- Test results
- localStorage verification results
- Cookie configuration verification
- Any blockers or decisions made

Begin by reading the design document, then proceed with TDD implementation.
```

### Expected Duration
- **Estimated**: 8-10 hours
- **Key Milestone**: Zero localStorage JWT access, E2E tests passing

---

## Agent 3: Code Review

### Launch Prompt

Copy and paste this prompt to launch the Code Review Agent:

```
You are an AI Code Reviewer Agent reviewing the NextAuth.js migration implementation for PodForger (Feature F070).

## Your Task
Verify that the implementation correctly replaces localStorage JWT authentication with NextAuth.js httpOnly cookie-based sessions, eliminating XSS token theft vulnerabilities.

## MANDATORY: Read These Documents First
1. Backend Design: docs/design/DD-F070-NextAuth-Migration-Backend.md
2. Frontend Design: docs/design/DD-F070-NextAuth-Migration-Frontend.md
3. Review Prompt: docs/prompts/F070-review-prompt.md
4. Implementation Reports:
   - docs/reports/F070-backend-implementation-report.md
   - docs/reports/F070-frontend-implementation-report.md

## Critical Security Checks
1. Run: grep -r "localStorage" frontend/lib --include="*.ts" --include="*.tsx" | grep -i "token\|jwt\|access"
   - MUST return ZERO results
2. Verify httpOnly=true in NextAuth cookie config
3. Verify backend reads JWT from cookie, not Authorization header
4. Verify password reset tokens are single-use and time-limited

## Review Checklist
Follow the complete checklist in docs/prompts/F070-review-prompt.md:
- Security verification (CRITICAL)
- Database migration verification (CRITICAL)
- API endpoint verification (HIGH)
- TDD compliance verification (CRITICAL)
- Code quality verification (HIGH)
- Performance verification (MEDIUM)

## Decision Criteria
PASS: Zero CRITICAL issues, Zero HIGH issues
FAIL: Any CRITICAL or HIGH issue found

## Output
Generate a code review report at:
docs/reports/F070-code-review-report.md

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
You are an AI Fixer Agent resolving code review issues for the NextAuth.js migration (Feature F070).

## Your Task
Fix all CRITICAL and HIGH issues identified in the code review report.

## MANDATORY: Read These Documents First
1. Code Review Report: docs/reports/F070-code-review-report.md
2. Backend Design: docs/design/DD-F070-NextAuth-Migration-Backend.md
3. Frontend Design: docs/design/DD-F070-NextAuth-Migration-Frontend.md

## Issues to Fix
[The code review report lists specific issues]

## Requirements
1. Fix each CRITICAL issue first
2. Fix each HIGH issue second
3. Maintain test coverage (don't break existing tests)
4. Run all tests after each fix
5. Document fixes made

## Verification
After fixes:
- All tests must pass
- Coverage must remain >= 85%
- Run security verification: grep for localStorage JWT
- Verify cookie configuration

## Output
After fixing all issues:
1. Update implementation reports with fixes made
2. Request new code review by notifying that fixes are complete

Begin by reading the code review report and understanding each issue.
```

### Expected Duration
- **Estimated**: 2-4 hours (depends on issues)
- **Key Milestone**: All issues resolved, ready for re-review

---

## Post-Implementation Steps

After successful code review (PASS):

### 1. Update Documentation

```bash
# Update db_datamodel.md with new tables
# (Implementation agent should have done this, verify)

# Update api-design.md with new endpoints
# (If not done, add the 3 new auth endpoints)
```

### 2. Manual Testing Checklist

- [ ] Register new user with email/password
- [ ] Login with email/password
- [ ] Verify no localStorage tokens (DevTools → Application → Local Storage)
- [ ] Verify session cookie exists (DevTools → Application → Cookies)
- [ ] Verify cookie is httpOnly (can't access via `document.cookie`)
- [ ] Test Google OAuth login (if credentials configured)
- [ ] Test password reset flow
- [ ] Test logout clears session
- [ ] Test session persists across tabs
- [ ] Test session persists after browser restart

### 3. Create Pull Request

```bash
git add .
git commit -m "feat(F070): Implement NextAuth.js migration

- Replace localStorage JWT with httpOnly cookie sessions
- Add Google OAuth support
- Implement secure password reset flow
- Update backend to validate cookies instead of Authorization header
- Comprehensive test coverage (85%+)

Security: Eliminates XSS token theft vulnerability

Closes #[issue-number]"

git push -u origin feature/F070-nextauth-migration

# Create PR via GitHub CLI
gh pr create --title "feat(F070): NextAuth.js Migration" --body "$(cat <<'EOF'
## Summary
- Replace localStorage JWT authentication with NextAuth.js httpOnly cookies
- Add Google OAuth provider
- Implement secure password reset flow
- Backend validates JWT from cookies instead of Authorization header

## Security Impact
- **Before**: JWT tokens in localStorage, vulnerable to XSS theft
- **After**: JWT in httpOnly cookies, immune to XSS

## Test Coverage
- Backend: 85%+
- Frontend: 80%+
- E2E tests: All passing

## Verification
- [x] Zero localStorage JWT references
- [x] Cookie is httpOnly=true
- [x] Migration tested (upgrade + downgrade)
- [x] All tests passing

## Test Plan
- [ ] Manual login/logout flow
- [ ] Manual Google OAuth (if configured)
- [ ] Manual password reset flow
- [ ] Verify no tokens in localStorage

🤖 Generated with Claude Code
EOF
)"
```

---

## Environment Variables Required

### Frontend (.env.local)
```bash
NEXTAUTH_URL=http://localhost:3000
NEXTAUTH_SECRET=<generate-with: openssl rand -base64 32>
GOOGLE_CLIENT_ID=<from-google-cloud-console>
GOOGLE_CLIENT_SECRET=<from-google-cloud-console>
NEXT_PUBLIC_API_URL=http://localhost:8000
```

### Backend (.env)
```bash
NEXTAUTH_SECRET=<same-as-frontend>
NEXTAUTH_URL=http://localhost:3000
GOOGLE_CLIENT_ID=<same-as-frontend>
GOOGLE_CLIENT_SECRET=<same-as-frontend>
FRONTEND_URL=http://localhost:3000
```

**IMPORTANT**: `NEXTAUTH_SECRET` must be identical on frontend and backend.

---

## Troubleshooting

### "Invalid token" errors
- Verify `NEXTAUTH_SECRET` is identical on both frontend and backend
- Check token hasn't expired (30-day default)

### "CORS error" with cookies
- Verify `allow_credentials=True` in backend CORS
- Verify frontend origin is in `allow_origins`
- Verify `credentials: 'include'` in fetch calls

### "Cookie not sent" errors
- Verify `sameSite: 'lax'` (not 'strict' for OAuth)
- Verify `secure: true` only in production (not localhost)
- Check browser third-party cookie settings

### Migration fails
- Run `alembic history` to check current state
- Try `alembic upgrade head --sql` to see generated SQL
- Check for constraint conflicts

---

## Timeline Summary

| Phase | Agent | Duration | Output |
|-------|-------|----------|--------|
| 1 | Backend Implementation | 6-8 hours | Implementation Report |
| 2 | Frontend Implementation | 8-10 hours | Implementation Report |
| 3 | Code Review | 2-3 hours | Review Report |
| 4 | Fixer (if needed) | 2-4 hours | Updated Reports |
| 5 | Manual Testing | 1-2 hours | Verified |
| 6 | PR & Merge | 1 hour | Merged |

**Total Estimated**: 20-28 hours (3-4 days)

---

**END OF AGENT LAUNCH DOCUMENT**
