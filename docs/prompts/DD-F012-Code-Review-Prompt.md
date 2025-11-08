# DD-F012: Authentication User Manager - Code Review Prompt

## Task Overview

You are tasked with performing a comprehensive code review of the **User Manager authentication test implementation**. The AI developer has implemented ~20 unit tests for critical authentication operations.

**Design Document:** `/mnt/c/dev/podforger/docs/design/DD-F012-Auth-User-Manager-TDD.md`
**Implementation Prompt:** `/mnt/c/dev/podforger/docs/prompts/DD-F012-Implementation-Prompt.md`

---

## Review Scope

### Test File to Review
```
tests/unit/auth/test_user_manager.py (20+ tests)
```

### Source File Being Tested
```
app/auth/user_manager.py (76 lines) - Target: ≥80% coverage
```

---

## Code Review Checklist

### 1. Coverage (CRITICAL)

**Verify:**
- [ ] user_manager.py: ≥80% line coverage

**Run:**
```bash
pytest tests/unit/auth/test_user_manager.py --cov=app/auth/user_manager --cov-report=term-missing
```

**Expected:**
```
app/auth/user_manager.py    76    14   81.58%  ✅
```

**If <80%:** REJECT

### 2. Test Category Completeness

**User Registration (5 tests)**
- [ ] Successful user creation
- [ ] Duplicate email rejection
- [ ] Password hashing (bcrypt verification)
- [ ] Weak password rejection
- [ ] Invalid email format rejection

**Authentication (5 tests)**
- [ ] Successful authentication
- [ ] Wrong password rejection
- [ ] Nonexistent user handling
- [ ] Inactive user cannot authenticate
- [ ] Case-insensitive email

**Password Management (5 tests)**
- [ ] Password reset success
- [ ] Forgot password token generation
- [ ] Reset token verification
- [ ] Expired token rejection
- [ ] Invalid token rejection

**User Lifecycle Events (5 tests)**
- [ ] After register sends email
- [ ] After login updates last_login
- [ ] After forgot password sends reset email
- [ ] After reset password confirms
- [ ] User deactivation

### 3. Security Review (CRITICAL)

**Password Security**
- [ ] Passwords never stored in plaintext
- [ ] bcrypt hashing verified (hash starts with "$2b$")
- [ ] Password strength validation tested
- [ ] Weak passwords rejected

**Token Security**
- [ ] Reset tokens are secure (≥32 characters)
- [ ] Token expiration tested (>1 hour expired)
- [ ] Invalid tokens rejected
- [ ] Token verification secure

**Email Security**
- [ ] Email validation tested
- [ ] Case-insensitive email handling
- [ ] Duplicate email prevention

### 4. Email Sending

**Email Mocking**
- [ ] Email sending properly mocked
- [ ] Welcome email on registration
- [ ] Password reset email with token
- [ ] Confirmation email on password reset
- [ ] Email recipient verification

### 5. Async Testing

**Async Patterns**
- [ ] `@pytest.mark.asyncio` on async tests
- [ ] Async/await used correctly
- [ ] AsyncMock for async operations

### 6. Test Quality

**Test Structure**
- [ ] Test names descriptive
- [ ] Docstrings present
- [ ] No TODO comments
- [ ] No hardcoded passwords in tests

**Test Independence**
- [ ] Database cleanup after tests
- [ ] No shared state
- [ ] Mock reset between tests

---

## Review Process

### Step 1: Automated Checks (5 minutes)

```bash
pytest tests/unit/auth/test_user_manager.py -v
pytest tests/unit/auth/test_user_manager.py --cov=app/auth/user_manager --cov-report=html
```

### Step 2: Security Review (15 minutes)

1. Password hashing validation
2. Token security validation
3. Email validation

### Step 3: Category Completeness (10 minutes)

Verify all 4 categories complete.

### Step 4: Generate Report (10 minutes)

---

## Rejection Criteria

- [ ] Coverage <80%
- [ ] ANY tests failing
- [ ] Password hashing not verified (bcrypt)
- [ ] Token security not tested
- [ ] Email sending not mocked
- [ ] <18 tests implemented
- [ ] Weak password allowed

---

## Report Template

```markdown
# DD-F012: Authentication User Manager - Code Review Report

**Reviewer:** [Your Name/AI]
**Date:** [YYYY-MM-DD]

## Executive Summary

- **Total Tests:** [Number] / ~20 expected
- **Coverage:** [X]% / 80% target
- **Status:** ✅ APPROVED / ❌ REJECTED

## Test Category Coverage

| Category | Tests | Status |
|----------|-------|--------|
| User Registration | 5 | ✅ |
| Authentication | 5 | ✅ |
| Password Management | 5 | ✅ |
| Lifecycle Events | 5 | ✅ |

## Security Review

### Password Security
✅ PASS / ❌ FAIL
- Hashing: [bcrypt verified?]
- Strength: [weak passwords rejected?]

### Token Security
✅ PASS / ❌ FAIL
- Generation: [≥32 chars?]
- Expiration: [tested?]
- Validation: [secure?]

### Email Security
✅ PASS / ❌ FAIL
- Validation: [tested?]
- Duplicates: [prevented?]

## Detailed Findings

[Issues found]

## Acceptance Decision

**DECISION:** ✅ APPROVED / ❌ REJECTED

---

**Output:** `/mnt/c/dev/podforger/docs/reports/DD-F012-Code-Review-Report.md`
```

---

**Estimated Time:** 40 minutes
**Priority:** HIGH
