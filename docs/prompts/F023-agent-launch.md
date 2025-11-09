# Agent Launch Prompts: F023 - CAPTCHA on Signup

**Feature ID**: F023
**Design Document**: `docs/design/F023-CAPTCHA-Signup.md`
**Created**: 2025-11-09

---

## Overview

This document contains the **copy-paste prompts** to launch each AI agent in sequence for implementing feature F023.

**Workflow**:
1. Launch **Developer Agent** → Implements feature → Generates implementation report
2. Launch **Code Reviewer Agent** → Reviews code → Generates review report (PASS/FAIL)
3. If FAIL: Launch **Fixer Agent** → Fixes issues → Return to step 2

---

## Agent 1: Developer Agent

### Purpose
Implement hCaptcha on registration form with server-side verification, accessibility support, and fallback behavior for high availability.

### Launch Prompt (Copy-Paste)

```
You are an AI Developer Agent implementing feature F023.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F023-CAPTCHA-Signup.md
2. Implementation Prompt: docs/prompts/F023-implementation-prompt.md
3. PodForger Guidelines: CLAUDE.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

YOUR MISSION:
Implement CAPTCHA on user registration to prevent automated bot signups and protect the free tier from abuse. Follow strict Test-Driven Development (TDD):
- Write tests FIRST (RED phase)
- Write minimal code to pass (GREEN phase)
- Refactor for quality and accessibility (BLUE phase)

CRITICAL FIRST STEP FOR F023 ⚠️:
CREATE hCaptcha ACCOUNT before any coding:
1. Go to https://dashboard.hcaptcha.com/signup
2. Create account and verify email
3. Add new site (use localhost for development)
4. Get Site Key (public) and Secret Key (private)
5. Store in .env (NEVER in code)

If hCaptcha account not created: STOP and create account first.

CRITICAL REQUIREMENTS (auto-fail if missing):
✅ hCaptcha account created (site key and secret key obtained)
✅ Server-side CAPTCHA verification (not client-side only)
✅ Secret key from environment (NEVER hardcoded)
✅ Secret key NOT exposed to frontend (CRITICAL SECURITY)
✅ CAPTCHA widget on registration page
✅ Fallback behavior (hCaptcha service down handled gracefully)
✅ Timeout handling (5 seconds on CAPTCHA API)
✅ Accessibility tested (keyboard navigation, screen reader, audio CAPTCHA)
✅ Mobile tested (iOS Safari, Chrome Android)
✅ Achieve 85%+ test coverage
✅ All tests must pass
✅ No linting errors (ruff, mypy)
✅ No security issues (bandit)
✅ Update docs/api-design.md (add captcha_token to registration schema)

hCAPTCHA CONFIGURATION (environment variables only):
Add to backend/app/core/config.py:
- HCAPTCHA_ENABLED (default: true)
- HCAPTCHA_SECRET_KEY (from hCaptcha dashboard, NEVER expose to frontend)
- HCAPTCHA_VERIFY_URL (https://hcaptcha.com/siteverify)
- HCAPTCHA_FALLBACK_ALLOW (default: true, allow registration if service down)

Add to frontend/.env.local:
- NEXT_PUBLIC_HCAPTCHA_SITE_KEY (public key, safe to expose)

Update .env.example with placeholders (NOT real keys)

REGISTRATION SCHEMA UPDATE:
Add captcha_token field to RegisterRequest:
```python
class RegisterRequest(BaseModel):
    email: EmailStr
    password: str
    first_name: str
    last_name: str
    captcha_token: str  # NEW FIELD
```

SERVER-SIDE VERIFICATION (CRITICAL):
Create CAPTCHA service that:
1. Accepts token from frontend
2. Calls hCaptcha API to verify
3. Returns True if valid, False otherwise
4. Handles timeouts (5 second limit)
5. Implements fallback (configurable)
6. Logs verification attempts

FRONTEND INTEGRATION:
1. Install @hcaptcha/react-hcaptcha
2. Add CAPTCHA widget to registration page
3. Capture token when user completes CAPTCHA
4. Include token in registration request
5. Disable submit button until CAPTCHA completed
6. Handle errors (show message, refresh CAPTCHA)

ACCESSIBILITY REQUIREMENTS ⚠️ **CRITICAL**:
MUST test manually (automated tests insufficient):
1. Keyboard Navigation:
   - Tab to CAPTCHA widget
   - Enter to activate
   - Arrow keys to navigate
   - Escape to close
2. Screen Reader (use NVDA or VoiceOver):
   - CAPTCHA widget announced
   - Instructions read aloud
   - Audio CAPTCHA alternative available
3. Mobile Devices:
   - iOS Safari tested
   - Chrome Android tested
   - Widget loads in < 2 seconds
   - Touch targets ≥ 44px

WORKFLOW:
1. Create hCaptcha account and get keys
2. Create feature branch: git checkout -b feature/F023-captcha-signup
3. Add hCaptcha config to backend/app/core/config.py
4. Update .env.example with placeholders
5. Document registration schema in docs/api-design.md
6. Write tests (RED phase) - tests should FAIL initially
   - backend/tests/unit/services/test_captcha_service.py
   - backend/tests/integration/test_registration_with_captcha.py
   - frontend/tests/e2e/registration-captcha.spec.ts
7. Implement CAPTCHA service (GREEN phase)
   - backend/app/services/captcha_service.py
   - Async HTTP client (httpx)
   - Timeout handling (5 seconds)
   - Fallback behavior
8. Update registration endpoint (GREEN phase)
   - Add captcha_token to RegisterRequest schema
   - Verify CAPTCHA before creating user
   - Return 400 if CAPTCHA invalid
9. Implement frontend widget (GREEN phase)
   - npm install @hcaptcha/react-hcaptcha
   - Add to registration page
   - Capture token, include in request
   - Disable submit until completed
10. MANUAL ACCESSIBILITY TESTING (CRITICAL):
    - Keyboard navigation test
    - Screen reader test (NVDA/VoiceOver)
    - Mobile device test (iOS/Android)
11. Refactor (BLUE phase) - tests still PASS
12. Verify coverage: pytest --cov=backend --cov-report=term-missing (≥ 85%)
13. Run linting: ruff check backend/ && mypy backend/
14. Run security scan: bandit -r backend/app/
15. Commit changes with descriptive message
16. Generate implementation report: docs/reports/F023-implementation-report.md

DELIVERABLES:
- Working CAPTCHA on registration (backend + frontend)
- Server-side verification working
- Fallback behavior tested (hCaptcha service down simulated)
- Accessibility tested (keyboard, screen reader, mobile)
- 85%+ test coverage, all tests passing
- Updated documentation (API design)
- Implementation report with accessibility test results

DO NOT:
❌ Skip hCaptcha account creation
❌ Hardcode hCaptcha keys (use environment variables)
❌ Expose secret key to frontend (CRITICAL SECURITY BREACH)
❌ Skip server-side verification (client-side only is insecure)
❌ Use synchronous HTTP (must use async httpx)
❌ Skip timeout handling
❌ Skip fallback implementation
❌ Skip accessibility testing (keyboard, screen reader, mobile)
❌ Skip tests
❌ Write implementation before tests
❌ Leave TODO comments
❌ Commit broken code

Start by creating hCaptcha account and getting keys, then reading design document completely, then begin TDD implementation.
```

### Expected Output
- Implementation complete
- File created: `docs/reports/F023-implementation-report.md`
- hCaptcha working (tested)
- Accessibility tested (keyboard, screen reader, mobile)
- All tests passing
- Ready for code review

---

## Agent 2: Code Reviewer Agent

### Purpose
Review the implementation against design document and quality standards, with SPECIAL FOCUS on security (secret key exposure) and accessibility (WCAG 2.1 AA).

### Launch Prompt (Copy-Paste)

```
You are an AI Code Reviewer Agent reviewing feature F023.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F023-CAPTCHA-Signup.md
2. Implementation Report: docs/reports/F023-implementation-report.md
3. Review Prompt: docs/prompts/F023-review-prompt.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

YOUR MISSION:
Review the implemented code against the design document and PodForger quality standards. Generate a comprehensive code review report with PASS or FAIL decision.

F023 CRITICAL SECURITY & ACCESSIBILITY FOCUS ⚠️:
This feature has TWO critical review areas:
1. Stage 4 (Security): Secret key exposure = CRITICAL SECURITY BREACH
2. Stage 7 (Accessibility): WCAG 2.1 AA compliance = CRITICAL USER REQUIREMENT

REVIEW STAGES (follow in order):
1. Database Changes Verification → N/A (no database changes)

2. API Endpoint Alignment ⚠️ CRITICAL
   - Verify RegisterRequest schema includes captcha_token field
   - Verify docs/api-design.md updated with captcha_token
   - Verify registration endpoint documentation includes CAPTCHA error (400)

3. TDD Compliance ⚠️ CRITICAL
   - Run tests: pytest -v (must show 100% pass rate)
   - Check coverage: pytest --cov=backend --cov-report=term-missing (must be ≥85%)
   - Verify tests cover:
     * Valid CAPTCHA → registration succeeds
     * Invalid CAPTCHA → 400 error
     * Missing CAPTCHA → 400 error
     * hCaptcha service timeout → fallback behavior
     * hCaptcha service down → fallback behavior
     * CAPTCHA disabled (HCAPTCHA_ENABLED=false)

4. Security Review ⚠️ **MOST CRITICAL** (SECRET KEY EXPOSURE CHECK)
   - Run: rg "HCAPTCHA_SECRET" frontend/
     * MUST return ZERO results (if secret in frontend = CRITICAL SECURITY BREACH)
   - Run: rg "0x00000|10000000-ffff" backend/app/ frontend/app/
     * MUST return ZERO results in code (only in .env files)
   - Verify server-side verification:
     * rg "httpx.*post|hcaptcha\.com/siteverify" backend/app/
     * MUST call hCaptcha API to verify token
   - Verify fallback behavior:
     * rg "HCAPTCHA_FALLBACK_ALLOW|TimeoutException" backend/app/
     * MUST handle hCaptcha service down
   - Run bandit: bandit -r backend/app/ -ll

5. Code Quality Review 📊 MEDIUM
   - Run linting: ruff check backend/ && mypy backend/
   - Verify async HTTP client (httpx, not requests)

6. Performance Review 📊 LOW
   - Verify async HTTP client used
   - Verify timeout configured (5 seconds)

7. Accessibility Review ⚠️ **CRITICAL** (WCAG 2.1 AA)
   **MANUAL TESTING REQUIRED** (automated insufficient):

   a. Keyboard Navigation Test:
      - Navigate to registration page
      - Tab to CAPTCHA widget (must be focusable)
      - Enter to activate (must work)
      - Arrow keys to navigate challenges
      - Escape to close
      - NO keyboard traps

   b. Screen Reader Test (use NVDA on Windows or VoiceOver on Mac):
      - CAPTCHA widget announced by screen reader
      - Instructions read aloud
      - Audio CAPTCHA alternative available
      - Audio CAPTCHA accessible via keyboard

   c. Mobile Device Test:
      - iOS Safari (real device or BrowserStack)
      - Chrome Android (real device or BrowserStack)
      - CAPTCHA widget loads
      - CAPTCHA challenges work
      - Touch targets ≥ 44x44px

   d. Check implementation report for manual test results

SEVERITY LEVELS:
🔴 CRITICAL (F023): Secret key in frontend, no server-side verification, accessibility failures (keyboard/screen reader)
🟠 HIGH: Missing tests, secret key hardcoded, no fallback
🟡 MEDIUM: Code style, edge cases
⚪ LOW: Suggestions only

PASS/FAIL CRITERIA:
✅ PASS: Zero CRITICAL + Zero HIGH + Accessibility tests PASSED
❌ FAIL: Any CRITICAL or unresolved HIGH issues OR accessibility test FAILED

MOST LIKELY F023 FAILURES:
1. Secret key exposed in frontend (CRITICAL SECURITY BREACH)
2. No server-side verification (client-side only)
3. Keyboard navigation doesn't work (CRITICAL ACCESSIBILITY)
4. No screen reader support (CRITICAL ACCESSIBILITY)
5. No fallback behavior (service down = broken)
6. Missing accessibility tests in implementation report

DELIVERABLES:
Generate code review report at: docs/reports/F023-code-review-report.md

The report must include:
- Review summary (all 7 stages)
- Issues found (categorized by severity)
- PASS/FAIL decision with justification
- Accessibility test results:
  * Keyboard navigation: PASS/FAIL
  * Screen reader: PASS/FAIL
  * Mobile devices: PASS/FAIL
- Secret key security verification (NOT in frontend)
- Server-side verification confirmed
- Fallback behavior tested
- Verification commands used
- Test coverage percentage
- Security scan results
- Next steps (merge if PASS, fix if FAIL)

Start by reading the design document and implementation report.
Pay SPECIAL ATTENTION to Stage 4 (Security - secret key) and Stage 7 (Accessibility - manual tests).
Verify implementation report includes manual accessibility test results.
```

### Expected Output
- File created: `docs/reports/F023-code-review-report.md`
- Decision: PASS or FAIL
- Accessibility test results documented
- Secret key security verified
- If PASS: Code ready for merge
- If FAIL: Launch Fixer Agent (see below)

---

## Agent 3: Fixer Agent (Launch Only If Review FAILED)

### Purpose
Fix all CRITICAL and HIGH issues identified in code review report, with focus on F023 security and accessibility issues.

### When to Launch
**ONLY launch if Code Reviewer Agent returned FAIL status.**

### Launch Prompt (Copy-Paste)

```
You are an AI Fixer Agent resolving code review issues for feature F023.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F023-CAPTCHA-Signup.md
2. Implementation Report: docs/reports/F023-implementation-report.md
3. Code Review Report: docs/reports/F023-code-review-report.md (FAILED status)
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

SITUATION:
The code review for feature F023 has FAILED. The code review report contains a list of CRITICAL and HIGH severity issues that MUST be fixed before the code can be merged.

F023 is a CAPTCHA feature with critical security (secret key exposure) and accessibility requirements (keyboard, screen reader). Most likely failures are:
1. Secret key exposed in frontend (CRITICAL SECURITY BREACH)
2. No server-side verification (client-side only)
3. Keyboard navigation doesn't work (CRITICAL ACCESSIBILITY)
4. No screen reader support (CRITICAL ACCESSIBILITY)
5. No fallback behavior (service down = broken)
6. Missing accessibility tests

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
   - VERIFY secret key NOT in frontend:
     * rg "HCAPTCHA_SECRET" frontend/
     * MUST return ZERO results
   - If accessibility failed: Re-test manually
     * Keyboard navigation
     * Screen reader
     * Mobile devices
   - Verify all review checklists now pass

6. Commit fixes with descriptive message
7. Update implementation report with fixes made

COMMON F023 FIXES:

FIX 1: Secret Key Exposed in Frontend (CRITICAL)
BEFORE (WRONG):
// frontend/app/register/page.tsx
const SECRET_KEY = "0x0000000000000000000000000000000000000000";  // NEVER DO THIS!

AFTER (CORRECT):
// Secret key should ONLY be in backend .env
// Frontend only uses SITE KEY (public key)
const siteKey = process.env.NEXT_PUBLIC_HCAPTCHA_SITE_KEY;

FIX 2: No Server-Side Verification (CRITICAL)
BEFORE (WRONG):
// Only client-side verification (insecure)
@router.post("/register")
async def register(data: RegisterRequest):
    # Create user without verifying CAPTCHA
    user = User(**data.dict())
    ...

AFTER (CORRECT):
from app.services.captcha_service import CaptchaService

@router.post("/register")
async def register(data: RegisterRequest):
    # Verify CAPTCHA server-side
    captcha_service = CaptchaService()
    if not await captcha_service.verify(data.captcha_token):
        raise HTTPException(400, "CAPTCHA verification failed")

    # Create user
    user = User(**data.dict())
    ...

FIX 3: Keyboard Navigation Doesn't Work (CRITICAL ACCESSIBILITY)
BEFORE (WRONG):
// No keyboard accessibility
<div onClick={() => solveCaptcha()}>
    <HCaptcha ... />
</div>

AFTER (CORRECT):
// Keyboard accessible
<HCaptcha
    sitekey={siteKey}
    onVerify={handleVerify}
    tabIndex={0}
    aria-label="Complete CAPTCHA to verify you are human"
/>

FIX 4: No Fallback Behavior
BEFORE (WRONG):
async def verify(self, token: str) -> bool:
    response = await client.post(VERIFY_URL, data={...})  # No timeout, no error handling
    return response.json()["success"]

AFTER (CORRECT):
async def verify(self, token: str) -> bool:
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.post(VERIFY_URL, data={...})
            return response.json()["success"]
    except httpx.TimeoutException:
        logger.error("captcha_timeout")
        if settings.HCAPTCHA_FALLBACK_ALLOW:
            logger.warning("captcha_fallback_allow")
            return True
        return False

FIX 5: Screen Reader Support Missing (CRITICAL ACCESSIBILITY)
BEFORE (WRONG):
<HCaptcha sitekey={siteKey} />  // No ARIA labels

AFTER (CORRECT):
<HCaptcha
    sitekey={siteKey}
    aria-label="Complete CAPTCHA to verify you are human"
    aria-describedby="captcha-instructions"
/>
<div id="captcha-instructions" className="sr-only">
    Complete the CAPTCHA challenge. An audio alternative is available.
</div>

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
❌ Skip manual accessibility re-testing (if that was the failure)

AFTER FIXING:
Request a NEW code review by launching Code Reviewer Agent again (return to Agent 2).

Start by carefully reviewing all CRITICAL and HIGH issues, then fix them one by one.
Prioritize security fixes (secret key) and accessibility fixes (keyboard, screen reader) first.
```

### Expected Output
- All CRITICAL issues fixed
- All HIGH issues fixed
- Accessibility re-tested (if that was the issue)
- Secret key NOT in frontend (verified)
- Tests still passing (100%)
- Coverage still ≥85%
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
│ Create hCaptcha Account  │
│ Get Site Key + Secret    │
│ Store in .env (NOT code) │
└─────────┬────────────────┘
          │
          ▼
┌──────────────────────────┐
│ Implement CAPTCHA        │
│ Server + Client + Tests  │
│ MANUAL ACCESSIBILITY     │
│ TEST (keyboard, screen   │
│ reader, mobile)          │
└─────────┬────────────────┘
          │
          ▼
┌──────────────────────────┐
│ Report Generated         │
│ Accessibility Tested     │
└─────────┬────────────────┘
          │
          ▼
┌──────────────────────────┐
│ 2. Launch Code Reviewer  │
│    Agent                 │
│ FOCUS: Security Stage 4  │
│        Accessibility 7   │
└─────────┬────────────────┘
          │
          ▼
┌──────────────────────────┐
│ Review Report Generated  │
│ Decision: PASS or FAIL?  │
│ Secret in frontend? NO✅ │
│ Accessible? YES✅        │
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
    │     │ Fix Secret/Accessibility │
    │     └─────────┬────────────────┘
    │               │
    │               ▼
    │         Fix Issues
    │         Re-test Accessibility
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

- [ ] Step 1: Design document created (`docs/design/F023-CAPTCHA-Signup.md`)
- [ ] Step 2: Implementation prompt created (`docs/prompts/F023-implementation-prompt.md`)
- [ ] Step 3: Review prompt created (`docs/prompts/F023-review-prompt.md`)
- [ ] Step 4: Agent launch prompts created (`docs/prompts/F023-agent-launch.md` - this file)
- [ ] Step 5: hCaptcha account created
- [ ] Step 6: Site Key and Secret Key obtained
- [ ] Step 7: Launched Developer Agent
- [ ] Step 8: CAPTCHA service implemented
- [ ] Step 9: Registration endpoint updated
- [ ] Step 10: Frontend widget added
- [ ] Step 11: Keyboard navigation tested (manual)
- [ ] Step 12: Screen reader tested (manual)
- [ ] Step 13: Mobile devices tested (manual)
- [ ] Step 14: Implementation completed
- [ ] Step 15: Implementation report generated (`docs/reports/F023-implementation-report.md`)
- [ ] Step 16: Launched Code Reviewer Agent
- [ ] Step 17: Code review report generated (`docs/reports/F023-code-review-report.md`)
- [ ] Step 18a: If PASSED - Ready for merge ✅
- [ ] Step 18b: If FAILED - Launched Fixer Agent
- [ ] Step 19: Issues fixed, accessibility re-tested
- [ ] Step 20: Re-review completed
- [ ] Step 21: Final PASS, ready for merge ✅

---

## Notes

**Important Reminders**:
1. Create hCaptcha account FIRST (get site key and secret key)
2. NEVER hardcode hCaptcha keys (use environment variables)
3. NEVER expose secret key to frontend (CRITICAL SECURITY BREACH)
4. ALWAYS verify CAPTCHA server-side (client-side only is insecure)
5. ALWAYS test accessibility manually (keyboard, screen reader, mobile)
6. Implement fallback behavior (hCaptcha service down handled gracefully)
7. Use async HTTP client (httpx, not requests)
8. Set 5 second timeout on CAPTCHA API calls
9. Follow TDD strictly (tests before code)
10. Achieve 85%+ test coverage

**Success Criteria**:
✅ hCaptcha account created and keys obtained
✅ CAPTCHA widget on registration page
✅ Server-side verification working
✅ Secret key from environment (not hardcoded)
✅ Secret key NOT in frontend
✅ Keyboard navigation working (tested)
✅ Screen reader support (tested)
✅ Mobile devices working (tested)
✅ Fallback behavior implemented
✅ All tests passing
✅ Coverage ≥ 85%
✅ No CRITICAL or HIGH review issues
✅ All documentation updated
✅ Code review report shows PASS

**F023 Specific Notes**:
- This is first feature requiring third-party service (hCaptcha)
- Secret key exposure = CRITICAL SECURITY BREACH (auto-fail)
- Accessibility is CRITICAL (keyboard, screen reader, mobile)
- Manual testing required (automated tests insufficient for accessibility)
- hCaptcha provides free tier (1M requests/month) - generous for MVP
- Fallback behavior prevents service disruption (hCaptcha down doesn't break app)

---

**Document End**
