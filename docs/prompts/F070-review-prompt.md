# F070 Code Review Prompt

**Feature**: NextAuth.js Migration
**Design Documents**:
- `docs/design/DD-F070-NextAuth-Migration-Backend.md`
- `docs/design/DD-F070-NextAuth-Migration-Frontend.md`
**Workflow**: Workflow A - Full Pipeline (Phase 4: Code Review)

---

## Agent Instructions

You are an **AI Code Reviewer Agent** reviewing the NextAuth.js migration implementation for PodForger.

### Primary Objective
Verify that the implementation correctly replaces localStorage JWT authentication with NextAuth.js httpOnly cookie-based sessions, eliminating XSS token theft vulnerabilities.

---

## MANDATORY: Read Before Review

1. **Backend Design**: `docs/design/DD-F070-NextAuth-Migration-Backend.md`
2. **Frontend Design**: `docs/design/DD-F070-NextAuth-Migration-Frontend.md`
3. **Implementation Reports**:
   - `docs/reports/F070-backend-implementation-report.md`
   - `docs/reports/F070-frontend-implementation-report.md`
4. **AI Development Guideline**: `docs/AI_DEVELOPMENT_GUIDELINE.md`

---

## Review Checklist

### 1. Security Verification (CRITICAL)

#### 1.1 Frontend: No localStorage JWT
```bash
# Run this command and verify ZERO results
grep -r "localStorage" frontend/lib --include="*.ts" --include="*.tsx" | grep -i "token\|jwt\|access"
```

**Pass Criteria**: Zero matches for JWT/token localStorage access

**Files to Check**:
- [ ] `frontend/lib/hooks/useAuth.ts` - No localStorage
- [ ] `frontend/lib/api/client.ts` - No localStorage, no Authorization header
- [ ] `frontend/components/episodes/UnifiedAudioPlayer.tsx` - No localStorage
- [ ] `frontend/components/episodes/WaveformAudioPlayer.tsx` - No localStorage
- [ ] `frontend/lib/hooks/usePodcasts.ts` - No localStorage
- [ ] `frontend/lib/hooks/useRecentEpisodes.ts` - No localStorage
- [ ] `frontend/src/services/audioService.ts` - No localStorage

**Review Questions**:
- Does ANY file access `localStorage.getItem('access_token')`? → **FAIL if yes**
- Does ANY file set `Authorization: Bearer` header from localStorage? → **FAIL if yes**
- Does the API client use `credentials: 'include'`? → **FAIL if no**

#### 1.2 Frontend: Cookie Configuration
**Check** `frontend/app/api/auth/[...nextauth]/route.ts`:

```typescript
// MUST have these cookie settings
cookies: {
  sessionToken: {
    name: 'podforger-session',
    options: {
      httpOnly: true,      // CRITICAL: Must be true
      sameSite: 'lax',     // CRITICAL: Must be 'lax' or 'strict'
      secure: process.env.NODE_ENV === 'production',
    }
  }
}
```

**Pass Criteria**:
- [ ] Cookie name is `podforger-session`
- [ ] `httpOnly: true` is set
- [ ] `sameSite: 'lax'` is set
- [ ] `secure` is true in production

#### 1.3 Backend: Cookie Validation
**Check** `backend/app/core/nextauth.py`:

- [ ] Decodes JWT from cookie, not Authorization header
- [ ] Uses correct algorithm (HS256)
- [ ] Verifies expiration
- [ ] Handles expired tokens with 401
- [ ] Handles invalid tokens with 401

**Check** `backend/app/api/dependencies.py`:

- [ ] `get_current_user` extracts cookie from request
- [ ] Does NOT use `Depends(oauth2_scheme)` or Authorization header
- [ ] Returns 401 for missing cookie
- [ ] Returns 401 for invalid/expired token
- [ ] Returns 403 for inactive user

#### 1.4 Password Reset Security
**Check** `backend/app/services/password_reset_service.py`:

- [ ] Tokens are cryptographically secure (32+ bytes)
- [ ] Tokens expire after 1 hour
- [ ] Tokens are single-use (marked as used after reset)
- [ ] Forgot-password doesn't reveal if email exists

---

### 2. Database Migration Verification (CRITICAL)

**File**: `backend/alembic/versions/2025_12_03_1000_f070_nextauth_migration.py`

#### 2.1 Migration Completeness
- [ ] `google_id` column added to `users` table
- [ ] `password_reset_tokens` table created with all fields
- [ ] `session_type` column added to `user_sessions`
- [ ] `csrf_token` column added to `user_sessions`
- [ ] All indexes created

#### 2.2 Rollback Verification
- [ ] `downgrade()` function removes all added columns
- [ ] `downgrade()` function drops `password_reset_tokens` table
- [ ] Migration tested: `alembic upgrade head` succeeds
- [ ] Rollback tested: `alembic downgrade -1` succeeds

#### 2.3 Documentation Sync
- [ ] `docs/db_datamodel.md` updated with new table
- [ ] `docs/db_datamodel.md` updated with modified columns
- [ ] Table count updated (53 → 54)

---

### 3. API Endpoint Verification (HIGH)

#### 3.1 New Endpoints Exist
- [ ] `POST /api/v1/auth/oauth/google` - Google OAuth callback
- [ ] `POST /api/v1/auth/forgot-password` - Request password reset
- [ ] `POST /api/v1/auth/reset-password` - Complete password reset
- [ ] `GET /api/v1/auth/session` - Get current session (optional)

#### 3.2 Request/Response Schemas Match Design
**Google OAuth** (`POST /api/v1/auth/oauth/google`):
```json
// Request
{ "email": "string", "name": "string", "picture": "string?", "sub": "string" }
// Response
{ "id": "int", "email": "string", "name": "string", "tier": "string", "is_verified": "bool" }
```

**Forgot Password** (`POST /api/v1/auth/forgot-password`):
```json
// Request
{ "email": "string" }
// Response
{ "message": "If that email exists, a password reset link was sent." }
```

**Reset Password** (`POST /api/v1/auth/reset-password`):
```json
// Request
{ "token": "string", "new_password": "string" }
// Response
{ "message": "Password reset successful" }
```

#### 3.3 CORS Configuration
**Check** `backend/app/main.py`:
- [ ] `allow_credentials=True` is set
- [ ] `allow_origins` includes frontend URL
- [ ] No wildcard (`*`) in origins when credentials enabled

---

### 4. TDD Compliance Verification (CRITICAL)

#### 4.1 Test Coverage
```bash
# Backend coverage
pytest --cov=backend/app/core/nextauth --cov=backend/app/services/password_reset_service --cov-report=term-missing

# Frontend coverage
npm run test:coverage -- --collectCoverageFrom='lib/hooks/useAuth.ts' --collectCoverageFrom='lib/api/client.ts'
```

**Pass Criteria**:
- [ ] Backend: ≥85% coverage for new code
- [ ] Frontend: ≥80% coverage for auth code

#### 4.2 Test Quality
**Backend Tests** (`backend/tests/unit/core/test_nextauth.py`):
- [ ] Tests valid token decoding
- [ ] Tests expired token rejection
- [ ] Tests invalid token rejection
- [ ] Tests missing cookie handling

**Backend Tests** (`backend/tests/unit/services/test_password_reset_service.py`):
- [ ] Tests token generation
- [ ] Tests valid token validation
- [ ] Tests expired token rejection
- [ ] Tests used token rejection

**Backend Tests** (`backend/tests/integration/api/test_auth_*.py`):
- [ ] Tests Google OAuth user creation
- [ ] Tests Google OAuth user linking
- [ ] Tests forgot-password flow
- [ ] Tests reset-password flow

**Frontend Tests** (`frontend/tests/unit/hooks/useAuth.test.ts`):
- [ ] Tests user returned when session exists
- [ ] Tests no user when no session
- [ ] Tests loading state
- [ ] Tests signIn calls NextAuth
- [ ] Tests signOut calls NextAuth
- [ ] Tests NO localStorage access

**Frontend Tests** (`frontend/tests/e2e/specs/auth-nextauth.spec.ts`):
- [ ] Tests login with email/password
- [ ] Tests session persistence
- [ ] Tests logout clears session
- [ ] Tests httpOnly cookie
- [ ] Tests no localStorage tokens
- [ ] Tests protected route redirect

---

### 5. Code Quality Verification (HIGH)

#### 5.1 Linting and Type Checking
```bash
# Backend
ruff check backend/app/core/nextauth.py
ruff check backend/app/services/password_reset_service.py
mypy backend/app/core/nextauth.py
mypy backend/app/services/password_reset_service.py

# Frontend
npm run lint
npm run type-check
```

**Pass Criteria**: Zero errors

#### 5.2 Docstrings and Comments
- [ ] All public functions have docstrings
- [ ] Complex logic has explanatory comments
- [ ] No TODO comments (create issues instead)
- [ ] No console.log in production code

#### 5.3 Error Handling
- [ ] All exceptions caught and handled appropriately
- [ ] Error messages are user-friendly
- [ ] HTTP status codes are correct (401 for auth, 400 for validation)

---

### 6. Performance Verification (MEDIUM)

#### 6.1 Token Validation Performance
- [ ] JWT validation does NOT make database calls
- [ ] User fetch uses indexed lookup (primary key)
- [ ] No N+1 queries

#### 6.2 Frontend Performance
- [ ] Session check doesn't block page render
- [ ] useSession() uses SWR/caching properly
- [ ] Login flow completes in <2s

---

## Severity Classification

### CRITICAL (Must Fix Before Merge)
- Any localStorage JWT access remaining
- httpOnly not set to true
- Missing cookie validation in backend
- Security vulnerabilities in password reset
- Test coverage < 85%
- Migration doesn't work

### HIGH (Should Fix Before Merge)
- Missing tests for key functionality
- CORS misconfiguration
- Docstrings missing on public functions
- Type errors

### MEDIUM (Should Fix, Can Defer)
- Performance optimizations
- Code style inconsistencies
- Missing edge case tests

### LOW (Nice to Have)
- Additional documentation
- Refactoring suggestions
- Alternative approaches

---

## Review Output Template

Generate your review report in: `docs/reports/F070-code-review-report.md`

```markdown
# F070 Code Review Report

**Feature**: NextAuth.js Migration
**Review Date**: [DATE]
**Reviewer**: AI Code Reviewer Agent
**Decision**: PASS / FAIL

---

## Summary
[1-2 paragraph summary of review findings]

---

## Security Verification Results

### localStorage JWT Check
- **Result**: PASS / FAIL
- **Evidence**: [grep command output]
- **Files Checked**: [list]

### Cookie Configuration Check
- **Result**: PASS / FAIL
- **httpOnly**: [true/false]
- **sameSite**: [value]
- **secure**: [value]

### Backend Token Validation
- **Result**: PASS / FAIL
- **Findings**: [details]

### Password Reset Security
- **Result**: PASS / FAIL
- **Findings**: [details]

---

## Database Migration Verification

- **Migration Exists**: YES / NO
- **Upgrade Works**: YES / NO
- **Downgrade Works**: YES / NO
- **Documentation Updated**: YES / NO

---

## TDD Compliance

- **Backend Coverage**: [XX%]
- **Frontend Coverage**: [XX%]
- **All Tests Pass**: YES / NO

---

## Issues Found

### CRITICAL
1. [Issue description] - [File:Line]
   - **Impact**: [description]
   - **Fix Required**: [description]

### HIGH
1. [Issue description] - [File:Line]

### MEDIUM
1. [Issue description] - [File:Line]

### LOW
1. [Issue description] - [File:Line]

---

## Checklist Summary

| Category | Items | Passed | Failed |
|----------|-------|--------|--------|
| Security | X | X | X |
| Database | X | X | X |
| API | X | X | X |
| TDD | X | X | X |
| Quality | X | X | X |

---

## Decision

**PASS** - No CRITICAL or HIGH issues found. Ready for merge.

OR

**FAIL** - [X] CRITICAL and [Y] HIGH issues must be resolved before merge.

---

## Next Steps
[If FAIL: List required fixes]
[If PASS: Proceed to Phase 5]
```

---

## Pass/Fail Criteria

**PASS Requirements**:
- Zero CRITICAL issues
- Zero HIGH issues
- All security checks pass
- Migration verified working
- Test coverage meets threshold

**FAIL Triggers**:
- ANY localStorage JWT access remaining
- Cookie not httpOnly
- Migration fails
- Test coverage < 85%
- Security vulnerability in password reset

---

**END OF REVIEW PROMPT**
