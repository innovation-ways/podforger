# Agent Launch Prompts: F021 - Email Verification Enforcement

**Feature ID**: F021
**Design Document**: `docs/design/F021-Email-Verification.md`
**Created**: 2025-11-09

---

## Overview

This document contains the **copy-paste prompts** to launch each AI agent in sequence for implementing feature F021.

**Workflow**:
1. Launch **Developer Agent** → Implements feature → Generates implementation report
2. Launch **Code Reviewer Agent** → Reviews code → Generates review report (PASS/FAIL)
3. If FAIL: Launch **Fixer Agent** → Fixes issues → Return to step 2

---

## Agent 1: Developer Agent

### Purpose
Implement email verification enforcement with SMTP integration following TDD (Test-Driven Development) and PodForger coding guidelines.

### Launch Prompt (Copy-Paste)

```
You are an AI Developer Agent implementing feature F021.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F021-Email-Verification.md
2. Implementation Prompt: docs/prompts/F021-implementation-prompt.md
3. PodForger Guidelines: CLAUDE.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

YOUR MISSION:
Implement email verification enforcement with SMTP integration following strict Test-Driven Development (TDD):
- Write tests FIRST (RED phase)
- Write minimal code to pass (GREEN phase)
- Refactor for quality (BLUE phase)

CRITICAL FIRST STEP FOR F021 ⚠️:
BEFORE creating any migration, check if FastAPI-Users already provides these fields:
- is_verified (BOOLEAN)
- verification_token (VARCHAR)
- verification_token_expires_at (TIMESTAMP)

Run this command FIRST:
psql -d podforger -c "\d users"

If fields exist: NO migration needed
If fields missing: Create migration

CRITICAL REQUIREMENTS (auto-fail if missing):
✅ Database check FIRST (migration may not be needed)
✅ SMTP configuration via environment variables (NEVER hardcode credentials)
✅ Manual email test (email MUST be actually received)
✅ Secure token generation (use secrets.token_urlsafe, NOT random.randint)
✅ Rate limiting on resend endpoint (3 per hour)
✅ Verification enforcement on podcast creation (unverified users get 403)
✅ HTML email template (responsive, mobile-friendly)
✅ Achieve 85%+ test coverage
✅ All tests must pass
✅ No linting errors (ruff, mypy)
✅ No security issues (bandit)
✅ Update docs/api-design.md (3 new endpoints)

SMTP CONFIGURATION (environment variables only):
Add to backend/app/core/config.py:
- SMTP_HOST
- SMTP_PORT
- SMTP_USERNAME
- SMTP_PASSWORD
- SMTP_FROM_EMAIL
- SMTP_FROM_NAME
- VERIFICATION_TOKEN_EXPIRY_HOURS (24 hours)
- FRONTEND_URL

Update .env.example with placeholders (NOT real credentials)

NEW API ENDPOINTS (document BEFORE coding):
1. POST /api/v1/auth/resend-verification (rate limited: 3/hour)
2. GET /api/v1/auth/verify-email?token={token}
3. POST /api/v1/admin/users/{user_id}/verify-email

WORKFLOW:
1. Check database: psql -d podforger -c "\d users"
2. Create feature branch: git checkout -b feature/F021-email-verification
3. Add SMTP settings to backend/app/core/config.py
4. Update .env.example with SMTP variables
5. Document endpoints in docs/api-design.md
6. Write tests (RED phase) - tests should FAIL initially
   - backend/tests/unit/services/test_email_service.py
   - backend/tests/unit/api/test_auth_verification.py
7. Implement email service (GREEN phase)
   - backend/app/services/email_service.py
   - backend/app/templates/email/verification_email.html
8. Implement API endpoints (GREEN phase)
   - backend/app/api/v1/auth.py (resend, verify)
   - backend/app/api/v1/admin/users.py (admin verify)
9. Add verification enforcement to protected endpoints
10. Implement frontend verification page
    - frontend/app/verify-email/page.tsx
11. MANUAL TEST: Send test email and verify it's received
    - python backend/scripts/test_smtp.py
    - Check inbox for email
    - Click verification link
    - Verify link works
12. Refactor (BLUE phase) - tests still PASS
13. Verify coverage: pytest --cov=backend --cov-report=term-missing (≥ 85%)
14. Run linting: ruff check backend/ && mypy backend/
15. Run security scan: bandit -r backend/app/
16. Commit changes with descriptive message
17. Generate implementation report: docs/reports/F021-implementation-report.md

DELIVERABLES:
- Working email verification system
- Email actually sends and is received
- Verification link works
- Unverified users blocked from creating podcasts
- 85%+ test coverage, all tests passing
- Database migration (if needed)
- Updated documentation (API design, possibly DB schema)
- Implementation report

DO NOT:
❌ Skip database check (migration may not be needed)
❌ Hardcode SMTP credentials (use environment variables)
❌ Skip manual email test (must verify email received)
❌ Use weak token generation (use secrets.token_urlsafe)
❌ Skip rate limiting on resend endpoint
❌ Skip verification enforcement on protected endpoints
❌ Skip tests
❌ Write implementation before tests
❌ Leave TODO comments
❌ Commit broken code

Start by checking database schema, then reading design document completely, then begin TDD implementation.
```

### Expected Output
- Implementation complete
- File created: `docs/reports/F021-implementation-report.md`
- Email verification working (tested manually)
- All tests passing
- Ready for code review

---

## Agent 2: Code Reviewer Agent

### Purpose
Review the implementation against design document and quality standards, with SPECIAL FOCUS on security (SMTP credentials, token generation, rate limiting, verification enforcement).

### Launch Prompt (Copy-Paste)

```
You are an AI Code Reviewer Agent reviewing feature F021.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F021-Email-Verification.md
2. Implementation Report: docs/reports/F021-implementation-report.md
3. Review Prompt: docs/prompts/F021-review-prompt.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

YOUR MISSION:
Review the implemented code against the design document and PodForger quality standards. Generate a comprehensive code review report with PASS or FAIL decision.

F021 CRITICAL SECURITY FOCUS ⚠️:
This feature handles email verification, SMTP credentials, and authentication.
Stage 4 (Security Review) is MOST CRITICAL for F021.

REVIEW STAGES (follow in order):
1. Database Changes Verification ⚠️ CRITICAL or N/A
   - Check implementation report: was migration created?
   - If NO migration: Stage 1 = N/A (FastAPI-Users already had fields)
   - If migration created: verify migration works + docs updated
   - ALWAYS verify database has is_verified, verification_token fields

2. API Endpoint Alignment ⚠️ CRITICAL
   - Extract all backend verification endpoints
   - Extract all frontend verification API calls
   - Compare: Backend URLs MUST EXACTLY match Frontend URLs
   - Verify docs/api-design.md updated with 3 endpoints:
     * POST /api/v1/auth/resend-verification
     * GET /api/v1/auth/verify-email?token={token}
     * POST /api/v1/admin/users/{user_id}/verify-email

3. TDD Compliance ⚠️ CRITICAL
   - Run tests: pytest -v (must show 100% pass rate)
   - Check coverage: pytest --cov=backend --cov-report=term-missing (must be ≥85%)
   - Verify tests cover:
     * Email service (send verification email)
     * Token generation (secure, unique, with expiry)
     * Resend endpoint (with rate limiting)
     * Verify endpoint (valid, invalid, expired tokens)
     * Verification enforcement (unverified users blocked)

4. Security Review ⚠️ CRITICAL (HIGHEST PRIORITY FOR F021)
   - Run bandit: bandit -r backend/app/ -ll
   - Check SMTP credentials:
     * rg "(smtp.*password).*=.*['\"]" backend/ (must return ZERO results)
     * All SMTP settings MUST use environment variables
     * Verify .env NOT committed to git
   - Check token security:
     * rg "secrets\.token" backend/app/ (must use secrets.token_urlsafe)
     * Verify tokens have UNIQUE constraint
     * Verify tokens have expiry (24 hours)
   - Check rate limiting:
     * rg "@limiter\.limit" backend/app/api/ (resend endpoint must have rate limit)
     * Verify rate limit is 3 per hour or stricter
   - Check verification enforcement:
     * rg "is_verified" backend/app/api/ (podcast endpoint must check)
     * Verify unverified users get 403 error
   - MANUAL EMAIL TEST:
     * Verify implementation report includes email test results
     * Email MUST have been received
     * Verification link MUST have worked
     * If email not received: AUTO-FAIL

5. Code Quality Review 📊 MEDIUM
   - Run linting: ruff check backend/ && mypy backend/
   - Check code structure (email service separate, no duplication)
   - Verify docstrings present

6. Performance Review 📊 MEDIUM
   - Check SMTP uses async (aiosmtplib, NOT smtplib)
   - Check verification_token has UNIQUE index

SEVERITY LEVELS:
🔴 CRITICAL (F021): SMTP credentials hardcoded, weak tokens, no rate limiting, verification not enforced, email not received
🟠 HIGH: Missing docs, email goes to spam, async not used
🟡 MEDIUM: Code style, edge cases
⚪ LOW: Suggestions only

PASS/FAIL CRITERIA:
✅ PASS: Zero CRITICAL + Zero HIGH issues + Manual email test PASSED
❌ FAIL: Any CRITICAL or unresolved HIGH issues OR manual email test FAILED

MOST LIKELY F021 FAILURES:
1. SMTP credentials hardcoded (not environment variables)
2. Email not actually sent/received (SMTP broken)
3. Weak token generation (not using secrets module)
4. No rate limiting on resend endpoint
5. Verification not enforced (unverified users can create podcasts)
6. No test coverage for email service

DELIVERABLES:
Generate code review report at: docs/reports/F021-code-review-report.md

The report must include:
- Review summary (all 6 stages)
- Issues found (categorized by severity)
- PASS/FAIL decision with justification
- Manual email test results (email received? link worked?)
- Verification commands used
- Test coverage percentage
- Security scan results
- Next steps (merge if PASS, fix if FAIL)

Start by reading the design document and implementation report, then proceed with systematic review.
Pay SPECIAL ATTENTION to Stage 4 (Security Review) for F021.
```

### Expected Output
- File created: `docs/reports/F021-code-review-report.md`
- Decision: PASS or FAIL
- Manual email test results documented
- If PASS: Code ready for merge
- If FAIL: Launch Fixer Agent (see below)

---

## Agent 3: Fixer Agent (Launch Only If Review FAILED)

### Purpose
Fix all CRITICAL and HIGH issues identified in code review report, with focus on F021 security issues.

### When to Launch
**ONLY launch if Code Reviewer Agent returned FAIL status.**

### Launch Prompt (Copy-Paste)

```
You are an AI Fixer Agent resolving code review issues for feature F021.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F021-Email-Verification.md
2. Implementation Report: docs/reports/F021-implementation-report.md
3. Code Review Report: docs/reports/F021-code-review-report.md (FAILED status)
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

SITUATION:
The code review for feature F021 has FAILED. The code review report contains a list of CRITICAL and HIGH severity issues that MUST be fixed before the code can be merged.

F021 is an email verification feature with security implications. Most likely failures are:
1. SMTP credentials hardcoded (not environment variables)
2. Email not actually sent/received (SMTP configuration broken)
3. Weak token generation (not using secrets.token_urlsafe)
4. No rate limiting on resend endpoint (abuse risk)
5. Verification not enforced on protected endpoints
6. Missing test coverage for email service

YOUR MISSION:
Fix all CRITICAL and HIGH issues identified in the code review report while maintaining test coverage and code quality.

WORKFLOW:
1. Read the code review report completely
2. Identify all CRITICAL issues (🔴)
3. Identify all HIGH issues (🟠)
4. For each issue:
   a. Understand what's wrong
   b. Fix the issue following TDD (write test if needed, then fix)
   c. Verify the fix works
   d. Document what you changed

5. After all fixes:
   - Run all tests: pytest -v (must pass 100%)
   - Check coverage: pytest --cov=backend --cov-report=term-missing (must be ≥85%)
   - Run linting: ruff check backend/ && mypy backend/
   - Run security scan: bandit -r backend/app/ -ll
   - If SMTP was issue: MANUALLY TEST EMAIL
     * python backend/scripts/test_smtp.py
     * Check inbox for email
     * Verify verification link works
   - Verify all review checklists now pass

6. Commit fixes with descriptive message
7. Update implementation report with fixes made

COMMON F021 FIXES:

FIX 1: SMTP Credentials Hardcoded
BEFORE (WRONG):
smtp_password = "mypassword123"

AFTER (CORRECT):
from app.core.config import settings
smtp_password = settings.SMTP_PASSWORD

FIX 2: Weak Token Generation
BEFORE (WRONG):
import random
token = str(random.randint(100000, 999999))

AFTER (CORRECT):
import secrets
token = secrets.token_urlsafe(32)

FIX 3: No Rate Limiting
BEFORE (WRONG):
@router.post("/auth/resend-verification")
async def resend_verification():
    ...

AFTER (CORRECT):
from slowapi import Limiter
limiter = Limiter(key_func=get_remote_address)

@router.post("/auth/resend-verification")
@limiter.limit("3/hour")
async def resend_verification():
    ...

FIX 4: Verification Not Enforced
BEFORE (WRONG):
@router.post("/podcasts")
async def create_podcast(user: User = Depends(get_current_user)):
    # Create podcast
    ...

AFTER (CORRECT):
@router.post("/podcasts")
async def create_podcast(user: User = Depends(get_current_user)):
    if not user.is_verified:
        raise HTTPException(403, "Email verification required")
    # Create podcast
    ...

FIX 5: Email Not Sent (SMTP Broken)
- Check SMTP_HOST, SMTP_PORT, SMTP_USERNAME, SMTP_PASSWORD in .env
- Verify using TLS (port 587 for Gmail)
- Check firewall/network allows SMTP
- Try telnet smtp.gmail.com 587
- Check if Gmail requires "App Password" instead of regular password

CRITICAL FIXES REQUIRED:
[The code review report will list specific CRITICAL issues here]

HIGH FIXES REQUIRED:
[The code review report will list specific HIGH issues here]

DO NOT:
❌ Skip any CRITICAL or HIGH issues
❌ Break existing tests while fixing
❌ Reduce test coverage
❌ Introduce new security issues
❌ Leave TODO comments
❌ Skip manual email test if SMTP was the issue

AFTER FIXING:
Request a NEW code review by launching Code Reviewer Agent again (return to Agent 2).

Start by carefully reviewing all CRITICAL and HIGH issues, then fix them one by one.
Prioritize security fixes (SMTP credentials, token generation, rate limiting, verification enforcement).
```

### Expected Output
- All CRITICAL issues fixed
- All HIGH issues fixed
- Tests still passing (100%)
- Coverage still ≥85%
- Manual email test passed (if SMTP was issue)
- Ready for re-review

### Next Step After Fixing
**Return to Agent 2** (Code Reviewer) to re-review the code with fixes applied.

---

## Workflow Summary

```
┌──────────────────────────┐
│ 1. Launch Developer      │
│    Agent                 │
└─────────┬────────────────┘
          │
          ▼
┌──────────────────────────┐
│ Check Database First     │
│ (migration may not be    │
│  needed if FastAPI-Users │
│  already has fields)     │
└─────────┬────────────────┘
          │
          ▼
┌──────────────────────────┐
│ Implement Email Verif    │
│ SMTP + Tokens + Tests    │
│ MANUAL EMAIL TEST        │
└─────────┬────────────────┘
          │
          ▼
┌──────────────────────────┐
│ Report Generated         │
│ Email Test Results       │
└─────────┬────────────────┘
          │
          ▼
┌──────────────────────────┐
│ 2. Launch Code Reviewer  │
│    Agent                 │
│ FOCUS: Security (Stage 4)│
└─────────┬────────────────┘
          │
          ▼
┌──────────────────────────┐
│ Review Report Generated  │
│ Decision: PASS or FAIL?  │
│ Email Test: PASS/FAIL?   │
└─────────┬────────────────┘
          │
    ┌─────┴─────┐
    │           │
    ▼           ▼
  PASS        FAIL
    │           │
    │           ▼
    │     ┌──────────────────────────┐
    │     │ 3. Launch Fixer Agent    │
    │     │ Fix SMTP/Token/Rate Limit│
    │     └─────────┬────────────────┘
    │               │
    │               ▼
    │         Fix Issues
    │         Manual Email Test
    │               │
    │               └──────────┐
    │                          │
    ▼                          ▼
  MERGE              Return to Step 2
                     (Re-review)
```

---

## Checklist for Feature Implementation

Use this checklist to track progress:

- [ ] Step 1: Design document created (`docs/design/F021-Email-Verification.md`)
- [ ] Step 2: Implementation prompt created (`docs/prompts/F021-implementation-prompt.md`)
- [ ] Step 3: Review prompt created (`docs/prompts/F021-review-prompt.md`)
- [ ] Step 4: Agent launch prompts created (`docs/prompts/F021-agent-launch.md` - this file)
- [ ] Step 5: Launched Developer Agent
- [ ] Step 6: Database checked (migration needed or not)
- [ ] Step 7: SMTP configured (environment variables)
- [ ] Step 8: Email service implemented
- [ ] Step 9: API endpoints implemented (3 endpoints)
- [ ] Step 10: Frontend verification page implemented
- [ ] Step 11: Manual email test PASSED (email received + link works)
- [ ] Step 12: Implementation completed
- [ ] Step 13: Implementation report generated (`docs/reports/F021-implementation-report.md`)
- [ ] Step 14: Launched Code Reviewer Agent
- [ ] Step 15: Code review report generated (`docs/reports/F021-code-review-report.md`)
- [ ] Step 16a: If PASSED - Ready for merge ✅
- [ ] Step 16b: If FAILED - Launched Fixer Agent
- [ ] Step 17: Issues fixed, manual email test re-run
- [ ] Step 18: Re-review completed
- [ ] Step 19: Final PASS, ready for merge ✅

---

## Notes

**Important Reminders**:
1. Check database FIRST (migration may not be needed)
2. NEVER hardcode SMTP credentials (use environment variables)
3. ALWAYS run manual email test (email must be received)
4. Use secrets.token_urlsafe for token generation (NOT random)
5. Add rate limiting to resend endpoint (3 per hour)
6. Enforce verification on podcast creation (unverified users get 403)
7. Follow TDD strictly (tests before code)
8. Achieve 85%+ test coverage
9. Stage 4 (Security) is MOST CRITICAL for F021

**Success Criteria**:
✅ Email actually sent and received
✅ Verification link works
✅ Unverified users blocked from creating podcasts
✅ All tests passing
✅ Coverage ≥ 85%
✅ No CRITICAL or HIGH review issues
✅ SMTP credentials from environment (not hardcoded)
✅ Secure token generation (secrets module)
✅ Rate limiting on resend endpoint
✅ All documentation updated
✅ Code review report shows PASS

**F021 Specific Notes**:
- This is first feature requiring SMTP (Gmail App Password recommended)
- Database migration may NOT be needed if FastAPI-Users already has fields
- Manual email test is MANDATORY (automated email testing is unreliable)
- Security is critical - any hardcoded credentials = AUTO-FAIL
- Unverified users MUST be blocked from creating podcasts (first line of defense against abuse)

---

**Document End**
