# Code Review Prompt: F023 - CAPTCHA on Signup

**Feature ID**: F023
**Design Document**: `docs/design/F023-CAPTCHA-Signup.md`
**Implementation Report**: `docs/reports/F023-implementation-report.md`
**Target Agent**: AI Code Reviewer Agent
**Created**: 2025-11-09

---

## Mission

You are an **AI Code Reviewer Agent** tasked with reviewing the implementation of:

**Feature**: CAPTCHA on Signup
**Design Document**: `docs/design/F023-CAPTCHA-Signup.md`

Your mission is to thoroughly review the implementation against the design document and PodForger quality standards, then generate a comprehensive code review report with a **PASS or FAIL** decision.

---

## Instructions

### 1. Read and Understand

**FIRST**: Read these documents completely:

**Required Reading**:
- [x] Design document: `docs/design/F023-CAPTCHA-Signup.md`
- [x] Implementation report: `docs/reports/F023-implementation-report.md`
- [x] `docs/AI_DEVELOPMENT_GUIDELINE.md` (review standards)
- [x] `CLAUDE.md` (PodForger coding guidelines)
- [x] `docs/api-design.md` (verify registration schema updated)

**Understand**:
- What was supposed to be implemented?
- What was actually implemented (per implementation report)?
- What are the critical verification points?
- What are the acceptance criteria?

---

## 2. Review Process

You will review the code in **7 stages** (added Stage 7 for Accessibility):

```
Stage 1: Database Changes Verification → N/A (no database changes)
Stage 2: API Endpoint Alignment ⚠️ CRITICAL (registration schema modified)
Stage 3: TDD Compliance ⚠️ CRITICAL
Stage 4: Security Review ⚠️ CRITICAL (secret key exposure check)
Stage 5: Code Quality Review 📊 MEDIUM
Stage 6: Performance Review 📊 LOW
Stage 7: Accessibility Review ⚠️ CRITICAL (WCAG 2.1 AA requirement)
```

For each stage, you will:
1. Run verification commands
2. Check against checklists
3. Document findings with severity levels
4. Make PASS/FAIL determination

---

## Stage 1: Database Changes Verification

**Status**: N/A (No database changes)

CAPTCHA verification is stateless. No database tables modified.

**Skip to Stage 2.**

---

## Stage 2: API Endpoint Alignment Verification ⚠️ CRITICAL

### 2.1 Check Registration Schema Update

**Commands to Run**:
```bash
# Check registration schema
cat backend/app/schemas/auth.py | grep -A 10 "class RegisterRequest"

# Verify captcha_token field added
rg "captcha_token" backend/app/schemas/auth.py
```

**Checklist**:
- [ ] `RegisterRequest` schema includes `captcha_token` field
- [ ] `captcha_token` is required (not optional)
- [ ] Field type is `str`
- [ ] Field has description

**Critical Issues** (FAIL if any found):
- ❌ **`captcha_token` field missing from RegisterRequest**
- ❌ **`captcha_token` is optional** (should be required)

---

### 2.2 API Documentation Update

**Commands to Run**:
```bash
# Check if api-design.md updated
git diff docs/api-design.md

# Search for captcha_token in docs
rg "captcha_token" docs/api-design.md
```

**Checklist**:
- [ ] `docs/api-design.md` has been modified
- [ ] POST `/api/v1/auth/register` documented with `captcha_token`
- [ ] Example request includes `captcha_token`
- [ ] Error responses documented (400 for invalid CAPTCHA)

**Critical Issues** (FAIL if any found):
- ❌ **Registration endpoint NOT documented with captcha_token**

---

### Stage 2 Summary

**API Alignment Review Result**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: [List any critical issues]

---

## Stage 3: TDD Compliance Verification ⚠️ CRITICAL

### 3.1 Test Existence Verification

**Commands to Run**:
```bash
# Find CAPTCHA test files
find backend/tests -name "*captcha*"

# Count test cases
pytest --collect-only backend/tests/ | grep -i "captcha"
```

**Checklist**:
- [ ] Test file exists: `backend/tests/unit/services/test_captcha_service.py`
- [ ] Test file exists: `backend/tests/integration/test_registration_with_captcha.py`
- [ ] Frontend test exists: `frontend/tests/e2e/registration-captcha.spec.ts`
- [ ] Tests cover:
  - Valid CAPTCHA token → registration succeeds
  - Invalid CAPTCHA token → registration fails (400)
  - Missing CAPTCHA token → registration fails
  - hCaptcha service timeout → fallback behavior
  - hCaptcha service down → fallback behavior
  - CAPTCHA disabled (HCAPTCHA_ENABLED=false)
  - Error message clarity

**Critical Issues** (FAIL if any found):
- ❌ **No tests for CAPTCHA service**
- ❌ **No tests for fallback behavior**
- ❌ **No frontend E2E tests**

---

### 3.2 Test Coverage Verification

**Commands to Run**:
```bash
# Run coverage analysis
cd backend
pytest --cov=app/services/captcha_service --cov-report=term-missing
pytest --cov=app/api/v1/auth --cov-report=term-missing
```

**Checklist**:
- [ ] CAPTCHA service coverage ≥ 85%
- [ ] Registration endpoint coverage ≥ 85%
- [ ] Overall coverage ≥ 85%

**Critical Issues** (FAIL if any found):
- ❌ **Test coverage < 85%**
- ❌ **Fallback behavior not tested**

---

### Stage 3 Summary

**TDD Compliance Review Result**: [ ] PASS  [ ] FAIL

**Test Coverage**: XX%

---

## Stage 4: Security Review ⚠️ CRITICAL

### 4.1 Secret Key Security ⚠️ **MOST CRITICAL**

**Commands to Run**:
```bash
# Check for hardcoded hCaptcha keys
rg "0x00000|10000000-ffff-ffff-ffff" backend/app/ frontend/app/
# Should return ZERO results in code (only in .env files)

# Verify secret key from environment
rg "settings\.HCAPTCHA_SECRET_KEY|HCAPTCHA_SECRET_KEY" backend/app/

# CRITICAL: Verify secret key NOT in frontend
rg "HCAPTCHA_SECRET" frontend/
# Should return ZERO results (CRITICAL SECURITY ISSUE if found)
```

**Checklist**:
- [ ] Secret key loaded from environment (settings.HCAPTCHA_SECRET_KEY)
- [ ] Site key loaded from environment (frontend)
- [ ] No hardcoded keys in code
- [ ] `.env` file NOT committed to git
- [ ] `.env.example` has placeholders only

**Critical Issues** (FAIL if any found):
- ❌ **Secret key hardcoded in code**
- ❌ **Secret key exposed in frontend** (CRITICAL SECURITY BREACH)
- ❌ **`.env` file committed with real keys**

---

### 4.2 Server-Side Verification ⚠️ **CRITICAL**

**Commands to Run**:
```bash
# Verify CAPTCHA service calls hCaptcha API
rg "httpx.*post|hcaptcha\.com/siteverify" backend/app/services/captcha_service.py

# Verify registration endpoint calls CAPTCHA service
rg "CaptchaService|verify.*captcha" backend/app/api/v1/auth.py
```

**Checklist**:
- [ ] CAPTCHA verification implemented server-side (not client-side only)
- [ ] Backend calls hCaptcha API to verify token
- [ ] Registration endpoint calls CAPTCHA service before creating user
- [ ] Invalid CAPTCHA returns 400 error

**Critical Issues** (FAIL if any found):
- ❌ **No server-side verification** (client-side only is insecure)
- ❌ **CAPTCHA not verified before user creation**

---

### 4.3 Fallback Behavior ⚠️

**Commands to Run**:
```bash
# Check fallback implementation
rg "HCAPTCHA_FALLBACK_ALLOW|TimeoutException" backend/app/services/captcha_service.py

# Verify timeout handling
rg "timeout.*5\.0|timeout=5" backend/app/services/captcha_service.py
```

**Checklist**:
- [ ] Timeout configured (5 seconds)
- [ ] Fallback behavior implemented (hCaptcha service down)
- [ ] Fallback configurable (HCAPTCHA_FALLBACK_ALLOW)
- [ ] Fallback usage logged

**Critical Issues** (FAIL if any found):
- ❌ **No timeout** (API call can hang forever)
- ❌ **No fallback** (service down = app broken)

---

### 4.4 CAPTCHA Token Privacy

**Commands to Run**:
```bash
# Check for CAPTCHA tokens in logs
rg 'logger.*token[^_]|log.*captcha_token' backend/app/
```

**Checklist**:
- [ ] Full CAPTCHA tokens NOT logged
- [ ] Token hashes acceptable for debugging
- [ ] No tokens in error messages returned to client

**High Issues** (should fix):
- 🟠 **Full CAPTCHA tokens logged** (privacy risk)

---

### Stage 4 Summary

**Security Review Result**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: [List any critical issues]

---

## Stage 5: Code Quality Review 📊 MEDIUM

### 5.1 Linting

**Commands to Run**:
```bash
# Run Ruff linter
cd backend
ruff check app/

# Run MyPy type checker
mypy app/
```

**Checklist**:
- [ ] Ruff check passes
- [ ] MyPy check passes
- [ ] Type hints present

---

### Stage 5 Summary

**Code Quality Review Result**: [ ] PASS  [ ] ACCEPTABLE  [ ] NEEDS IMPROVEMENT

---

## Stage 6: Performance Review 📊 LOW

### 6.1 Async HTTP Client

**Commands to Run**:
```bash
# Verify async HTTP client used
rg "async with httpx|httpx.AsyncClient" backend/app/services/captcha_service.py
```

**Checklist**:
- [ ] Uses async httpx (not synchronous requests)
- [ ] Timeout configured (5 seconds)
- [ ] Non-blocking operation

**Medium Issues** (can defer):
- 🟡 **Using synchronous HTTP client** (blocks event loop)

---

### Stage 6 Summary

**Performance Review Result**: [ ] GOOD  [ ] ACCEPTABLE

---

## Stage 7: Accessibility Review ⚠️ CRITICAL (WCAG 2.1 AA)

### 7.1 Keyboard Navigation Test **MANUAL TEST REQUIRED**

**Manual Testing**:
```bash
# Start dev server
npm run dev

# Navigate to registration page
# Test keyboard navigation:
# 1. Tab to CAPTCHA widget
# 2. Enter to activate
# 3. Arrow keys to navigate challenges
# 4. Escape to close
```

**Checklist**:
- [ ] Can Tab to CAPTCHA widget
- [ ] Can activate with Enter
- [ ] Can navigate with arrow keys
- [ ] Can close with Escape
- [ ] No keyboard traps

**Critical Issues** (FAIL if any found):
- ❌ **Cannot navigate to CAPTCHA with keyboard**
- ❌ **Keyboard trap** (cannot exit CAPTCHA)

---

### 7.2 Screen Reader Test **MANUAL TEST REQUIRED**

**Manual Testing**:
```bash
# Install screen reader (NVDA on Windows, VoiceOver on Mac)
# Navigate to registration page with screen reader
# Verify:
# 1. CAPTCHA widget announced
# 2. Instructions read aloud
# 3. Audio CAPTCHA alternative available
```

**Checklist**:
- [ ] CAPTCHA widget announced by screen reader
- [ ] Instructions clear
- [ ] Audio CAPTCHA alternative available
- [ ] Audio CAPTCHA accessible via keyboard

**Critical Issues** (FAIL if any found):
- ❌ **CAPTCHA widget not announced** (inaccessible to blind users)
- ❌ **No audio CAPTCHA alternative**

---

### 7.3 Mobile Device Test **MANUAL TEST REQUIRED**

**Manual Testing**:
```bash
# Test on real devices or BrowserStack:
# 1. iOS Safari (iPhone)
# 2. Chrome Android
# Verify:
# - CAPTCHA widget loads
# - CAPTCHA challenges work
# - Touch targets adequate (44x44px minimum)
```

**Checklist**:
- [ ] CAPTCHA works on iOS Safari
- [ ] CAPTCHA works on Chrome Android
- [ ] Widget loads in < 2 seconds
- [ ] Touch targets adequate size

**Critical Issues** (FAIL if any found):
- ❌ **CAPTCHA doesn't work on mobile**
- ❌ **Touch targets too small** (< 44px)

---

### 7.4 ARIA Labels

**Commands to Run**:
```bash
# Check ARIA labels in frontend
rg "aria-label|aria-describedby" frontend/app/register/
```

**Checklist**:
- [ ] CAPTCHA widget has aria-label
- [ ] Error messages have aria-live
- [ ] Instructions have proper semantics

**High Issues** (should fix):
- 🟠 **Missing ARIA labels** (reduced accessibility)

---

### Stage 7 Summary

**Accessibility Review Result**: [ ] PASS  [ ] FAIL

**Manual Tests Completed**:
- [ ] Keyboard navigation tested
- [ ] Screen reader tested
- [ ] Mobile devices tested

**Critical Issues Found**: [List any critical issues]

---

## Final Review Decision

### Review Summary

**Stage 1: Database Changes**: N/A

**Stage 2: API Alignment**: [ ] PASS  [ ] FAIL

**Stage 3: TDD Compliance**: [ ] PASS  [ ] FAIL

**Stage 4: Security**: [ ] PASS  [ ] FAIL

**Stage 5: Code Quality**: [ ] PASS  [ ] ACCEPTABLE

**Stage 6: Performance**: [ ] GOOD  [ ] ACCEPTABLE

**Stage 7: Accessibility**: [ ] PASS  [ ] FAIL

---

### Issues Found

**CRITICAL Issues** (must fix before merge):
1. [Issue description]

**HIGH Issues** (should fix before merge):
1. [Issue description]

**MEDIUM Issues** (can defer):
1. [Issue description]

---

### PASS/FAIL Decision

**Decision Criteria**:
- **PASS**: Zero CRITICAL + Zero HIGH + Accessibility tests passed
- **FAIL**: Any CRITICAL or unresolved HIGH issues OR accessibility failures

**FINAL DECISION**: [ ] ✅ PASS  [ ] ❌ FAIL

**Justification**: [Explain why PASS or FAIL]

---

## Output: Code Review Report

Generate comprehensive code review report:

**File**: `docs/reports/F023-code-review-report.md`
**Template**: Use `docs/reports/template/Code-Review-Report-Template.md`

**Report Must Include**:
- Review summary (all 7 stages)
- Issues found (categorized by severity)
- PASS/FAIL decision
- Accessibility test results (keyboard, screen reader, mobile)
- Secret key security verification
- Server-side verification confirmed
- Fallback behavior tested
- Verification commands used
- Test coverage results

---

## If Review FAILS

**Common F023 Failures**:
1. **Secret key in frontend** (CRITICAL SECURITY BREACH)
2. **No server-side verification** (client-side only)
3. **No fallback behavior** (service down = broken)
4. **Accessibility failures** (keyboard, screen reader)
5. **Missing tests** (< 85% coverage)

**Next Steps**:
1. Launch Fixer Agent
2. Provide Code Review Report
3. Re-run review after fixes

---

## If Review PASSES

If review PASS:
1. Generate Final Code Review Report with PASS
2. Code ready for merge
3. Monitor CAPTCHA success rate first 30 days

---

**Review Prompt End**
