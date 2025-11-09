# Code Review Prompt: F021 - Email Verification Enforcement

**Feature ID**: F021
**Design Document**: `docs/design/F021-Email-Verification.md`
**Implementation Report**: `docs/reports/F021-implementation-report.md`
**Target Agent**: AI Code Reviewer Agent
**Created**: 2025-11-09

---

## Mission

You are an **AI Code Reviewer Agent** tasked with reviewing the implementation of:

**Feature**: Email Verification Enforcement
**Design Document**: `docs/design/F021-Email-Verification.md`

Your mission is to thoroughly review the implementation against the design document and PodForger quality standards, then generate a comprehensive code review report with a **PASS or FAIL** decision.

---

## Instructions

### 1. Read and Understand

**FIRST**: Read these documents completely:

**Required Reading**:
- [x] Design document: `docs/design/F021-Email-Verification.md`
- [x] Implementation report: `docs/reports/F021-implementation-report.md`
- [x] `docs/AI_DEVELOPMENT_GUIDELINE.md` (review standards)
- [x] `CLAUDE.md` (PodForger coding guidelines)
- [x] `docs/db_datamodel.md` (check if migration was needed)
- [x] `docs/api-design.md` (verify new endpoints documented)

**Understand**:
- What was supposed to be implemented?
- What was actually implemented (per implementation report)?
- What are the critical verification points?
- What are the acceptance criteria?

---

### 2. Review Process

You will review the code in **6 stages**, each with specific checklists and verification steps:

```
Stage 1: Database Changes Verification ⚠️ CRITICAL (or N/A)
Stage 2: API Endpoint Alignment ⚠️ CRITICAL
Stage 3: TDD Compliance ⚠️ CRITICAL
Stage 4: Security Review ⚠️ CRITICAL (especially for F021)
Stage 5: Code Quality Review 📊 MEDIUM
Stage 6: Performance Review 📊 MEDIUM
```

For each stage, you will:
1. Run verification commands
2. Check against checklists
3. Document findings with severity levels
4. Make PASS/FAIL determination

---

## Stage 1: Database Changes Verification ⚠️ CRITICAL (or N/A)

### 1.1 Check Implementation Report

**Question**: Did the implementation report say a migration was created?

- [ ] **YES** - Migration created → Proceed with verification below
- [ ] **NO** - FastAPI-Users already had fields → Mark Stage 1 as N/A, skip to Stage 2

**Note**: It's EXPECTED that Stage 1 may be N/A for F021 if FastAPI-Users already provides `is_verified`, `verification_token`, and `verification_token_expires_at` fields.

---

### 1.2 Alembic Migration Verification (ONLY IF MIGRATION CREATED)

**Commands to Run**:
```bash
# List recent migrations
ls -la backend/alembic/versions/ | tail -5

# Check current migration status
cd backend && alembic current

# Verify migration details
cat backend/alembic/versions/2025_11_09_*_f021_*.py
```

**Checklist**:
- [ ] Migration file exists in `backend/alembic/versions/`
- [ ] Migration file named: `2025_11_09_HHMM_f021_add_email_verification_fields.py`
- [ ] Migration adds `is_verified BOOLEAN DEFAULT FALSE`
- [ ] Migration adds `verification_token VARCHAR(255) UNIQUE`
- [ ] Migration adds `verification_token_expires_at TIMESTAMP`
- [ ] `upgrade()` function is complete and correct
- [ ] `downgrade()` function is complete (not just `pass`)

**Critical Issues** (FAIL if any found):
- ❌ **Migration file does not exist** (when design doc says DB changes required and implementation report says migration created)
- ❌ **Migration `downgrade()` is empty or just `pass`**
- ❌ **Migration doesn't add required fields**

---

### 1.3 Migration Testing Verification (ONLY IF MIGRATION CREATED)

**Commands to Run**:
```bash
# Test upgrade
cd backend
alembic upgrade head

# Check current version
alembic current

# Test downgrade (rollback)
alembic downgrade -1

# Check reverted version
alembic current

# Upgrade again
alembic upgrade head
```

**Checklist**:
- [ ] `alembic upgrade head` executes without errors
- [ ] `alembic downgrade -1` executes without errors (rollback works)
- [ ] Database schema includes verification fields after migration

**Critical Issues** (FAIL if any found):
- ❌ **Migration upgrade fails with error**
- ❌ **Migration downgrade fails (rollback broken)**

---

### 1.4 docs/db_datamodel.md Update Verification (ONLY IF MIGRATION CREATED)

**Commands to Run**:
```bash
# Check if db_datamodel.md was modified
git diff docs/db_datamodel.md

# Search for verification fields documentation
rg "is_verified|verification_token" docs/db_datamodel.md
```

**Checklist**:
- [ ] `docs/db_datamodel.md` has been modified (in git diff)
- [ ] Users table documentation includes:
  - `is_verified` field (BOOLEAN, DEFAULT FALSE)
  - `verification_token` field (VARCHAR(255), UNIQUE, nullable)
  - `verification_token_expires_at` field (TIMESTAMP, nullable)

**Critical Issues** (FAIL if any found):
- ❌ **Migration exists but `docs/db_datamodel.md` NOT updated**
- ❌ **Documentation doesn't include new verification fields**

---

### 1.5 Database Schema Verification (ALWAYS CHECK, EVEN IF NO MIGRATION)

**Commands to Run**:
```bash
# Verify users table has verification fields
psql -d podforger -c "\d users"

# Check specific fields
psql -d podforger -c "SELECT column_name, data_type, is_nullable, column_default
FROM information_schema.columns
WHERE table_name = 'users'
AND column_name IN ('is_verified', 'verification_token', 'verification_token_expires_at');"
```

**Checklist**:
- [ ] `users` table has `is_verified` field
- [ ] `users` table has `verification_token` field (UNIQUE constraint)
- [ ] `users` table has `verification_token_expires_at` field

**Critical Issues** (FAIL if any found):
- ❌ **Verification fields missing from users table**
- ❌ **`verification_token` missing UNIQUE constraint**

---

### Stage 1 Summary

**Database Changes Review Result**: [ ] PASS  [ ] FAIL  [ ] N/A

**Critical Issues Found**: [List any critical issues or state "None - FastAPI-Users already provided fields"]

**High Issues Found**: [List any high issues]

---

## Stage 2: API Endpoint Alignment Verification ⚠️ CRITICAL

### 2.1 Check If API Changes Were Expected

**Question**: Does the design document (Section 3) indicate API endpoint changes?

- [x] **YES** - F021 adds 3 new API endpoints → Proceed with verification below

---

### 2.2 Extract Backend Endpoints

**Commands to Run**:
```bash
# Find all verification-related backend endpoints
cd backend
rg "@router\.(get|post)" app/api/ | grep -i verif

# Get detailed endpoint info
rg "@router\.(get|post)\(" app/api/v1/auth.py -A 1
rg "@router\.post\(" app/api/v1/admin/users.py -A 1
```

**Document All Endpoints**:
Create a table of all backend verification endpoints:

| Method | Backend URL | File Location | Expected? |
|--------|-------------|---------------|-----------|
| POST | /api/v1/auth/resend-verification | app/api/v1/auth.py:XX | ✅ YES |
| GET | /api/v1/auth/verify-email | app/api/v1/auth.py:XX | ✅ YES |
| POST | /api/v1/admin/users/{user_id}/verify-email | app/api/v1/admin/users.py:XX | ✅ YES |

**Checklist**:
- [ ] POST `/api/v1/auth/resend-verification` exists
- [ ] GET `/api/v1/auth/verify-email` exists
- [ ] POST `/api/v1/admin/users/{user_id}/verify-email` exists

**Critical Issues** (FAIL if any found):
- ❌ **Any of the 3 expected endpoints missing**

---

### 2.3 Extract Frontend API Calls

**Commands to Run**:
```bash
# Find all frontend verification API calls
cd frontend
rg "(fetch|axios)" | grep -i verif

# Get detailed API call info
rg "verify-email" -A 2 -B 2
```

**Document All Frontend API Calls**:
Create a table of all frontend verification API calls:

| Method | Frontend URL | File Location | Purpose |
|--------|--------------|---------------|---------|
| GET | /api/v1/auth/verify-email?token=${token} | app/verify-email/page.tsx:XX | Email verification |
| POST | /api/v1/auth/resend-verification | components/ResendVerification.tsx:XX | Resend email |

**Checklist**:
- [ ] Frontend calls `/api/v1/auth/verify-email?token=...`
- [ ] Frontend calls `/api/v1/auth/resend-verification`
- [ ] Admin panel calls `/api/v1/admin/users/{id}/verify-email` (if admin UI implemented)

---

### 2.4 Compare Backend vs Frontend URLs

**Create Comparison Table**:

| Backend URL | Frontend URL | Match? | Severity |
|-------------|--------------|--------|----------|
| POST /api/v1/auth/resend-verification | POST /api/v1/auth/resend-verification | ? | 🔴 CRITICAL if NO |
| GET /api/v1/auth/verify-email | GET /api/v1/auth/verify-email?token=... | ? | 🔴 CRITICAL if NO |
| POST /api/v1/admin/users/{user_id}/verify-email | POST /api/v1/admin/users/${userId}/verify-email | ? | 🔴 CRITICAL if NO |

**Checklist**:
- [ ] All backend endpoints have matching frontend calls
- [ ] URLs match exactly (no path mismatches)
- [ ] Query parameters consistent (token parameter)
- [ ] Path parameters consistent ({user_id} vs ${userId} is OK)
- [ ] HTTP methods match (GET/POST/etc)

**Critical Issues** (FAIL if any found):
- ❌ **Frontend calls `/auth/verify-email` but backend has `/api/v1/auth/verify-email`**
- ❌ **Backend endpoint exists but no frontend call**
- ❌ **Frontend call exists but no backend endpoint**
- ❌ **HTTP method mismatch**

---

### 2.5 API Documentation Verification

**Commands to Run**:
```bash
# Check if api-design.md was updated
git diff docs/api-design.md

# Search for new endpoints in docs
rg "verify-email|resend-verification" docs/api-design.md
```

**Checklist**:
- [ ] `docs/api-design.md` has been modified (in git diff)
- [ ] POST `/api/v1/auth/resend-verification` documented
- [ ] GET `/api/v1/auth/verify-email` documented
- [ ] POST `/api/v1/admin/users/{user_id}/verify-email` documented
- [ ] Endpoint documentation includes:
  - HTTP method and URL
  - Authentication requirements
  - Rate limiting info (resend: 3/hour)
  - Request schema with examples
  - Response schema with examples
  - Error responses (400, 403, 429)

**Critical Issues** (FAIL if any found):
- ❌ **Any of 3 endpoints NOT documented in `docs/api-design.md`**
- ❌ **Documentation doesn't mention rate limiting**
- ❌ **Documentation doesn't match actual implementation**

---

### 2.6 Request/Response Schema Validation

**Manual Review**:
For each endpoint, verify:

**POST /api/v1/auth/resend-verification**:
- Request: `{"email": "user@example.com"}`
- Response 200: `{"message": "Verification email sent"}`
- Response 429: `{"detail": "Too many requests. Try again later."}`

**GET /api/v1/auth/verify-email?token={token}**:
- Request: Query param `token`
- Response 200: `{"message": "Email verified successfully"}`
- Response 400: `{"detail": "Invalid or expired token"}`

**POST /api/v1/admin/users/{user_id}/verify-email**:
- Request: Path param `user_id`
- Response 200: `{"message": "User email verified"}`
- Response 404: `{"detail": "User not found"}`

**Checklist**:
- [ ] Backend Pydantic schemas match design doc
- [ ] Frontend TypeScript types match backend schemas
- [ ] docs/api-design.md examples match actual schemas
- [ ] Error responses documented

**High Issues** (should fix):
- 🟠 **Backend schema doesn't match design doc**
- 🟠 **Frontend types don't match backend schema**
- 🟠 **API docs examples don't match actual schemas**

---

### Stage 2 Summary

**API Alignment Review Result**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: [List any critical issues]

**High Issues Found**: [List any high issues]

---

## Stage 3: TDD Compliance Verification ⚠️ CRITICAL

### 3.1 Test Existence Verification

**Commands to Run**:
```bash
# Find all test files for email verification
find backend/tests -name "*email*" -o -name "*verif*"

# Count test cases
pytest --collect-only backend/tests/ | grep -i "verif"
```

**Checklist**:
- [ ] Test file exists: `backend/tests/unit/services/test_email_service.py`
- [ ] Test file exists: `backend/tests/unit/api/test_auth_verification.py`
- [ ] Tests cover:
  - Email service (send verification email)
  - Token generation (secure, unique)
  - Resend endpoint (with rate limiting)
  - Verify endpoint (success, invalid token, expired token)
  - Admin verification endpoint
  - Verification enforcement on protected endpoints

**Critical Issues** (FAIL if any found):
- ❌ **No tests exist for email service**
- ❌ **No tests for verification endpoints**
- ❌ **No tests for verification enforcement**

---

### 3.2 Test Execution Verification

**Commands to Run**:
```bash
# Run all tests
cd backend
pytest -v

# Run verification-specific tests
pytest -v -k "verif"

# Check for skipped tests
pytest -v | grep "SKIPPED"

# Check for test failures
pytest -v | grep "FAILED"
```

**Checklist**:
- [ ] All tests pass (100% pass rate)
- [ ] No skipped tests (unless explicitly justified)
- [ ] No test failures
- [ ] Tests execute quickly (< 30 seconds total)

**Critical Issues** (FAIL if any found):
- ❌ **Any tests failing**
- ❌ **Tests skipped without justification**

---

### 3.3 Test Coverage Verification

**Commands to Run**:
```bash
# Run coverage analysis
cd backend
pytest --cov=app/services/email_service --cov-report=term-missing
pytest --cov=app/api/v1/auth --cov-report=term-missing

# Check overall coverage percentage
pytest --cov=backend --cov-report=term | grep "TOTAL"
```

**Checklist**:
- [ ] Email service test coverage ≥ 85%
- [ ] Auth API test coverage ≥ 85%
- [ ] Overall test coverage ≥ 85%
- [ ] Critical paths covered:
  - Send verification email
  - Token generation and expiry
  - Resend with rate limiting
  - Verify valid/invalid/expired tokens
  - Verification enforcement

**Critical Issues** (FAIL if any found):
- ❌ **Test coverage < 85%**
- ❌ **Email sending not tested**
- ❌ **Rate limiting not tested**
- ❌ **Token expiry not tested**
- ❌ **Verification enforcement not tested**

**Coverage Analysis**:
- Email Service Coverage: XX%
- Auth API Coverage: XX%
- Overall Coverage: XX%
- Uncovered Lines: [List files with uncovered lines]

---

### 3.4 Test Quality Review

**Manual Review**: Read test code for quality

**Checklist**:
- [ ] Tests follow AAA pattern (Arrange, Act, Assert)
- [ ] Tests are isolated (don't depend on each other)
- [ ] Tests use descriptive names:
  - `test_send_verification_email_success`
  - `test_verify_email_with_invalid_token_returns_400`
  - `test_resend_verification_rate_limited_after_3_attempts`
  - `test_unverified_user_cannot_create_podcast`
- [ ] Tests cover happy path AND error cases
- [ ] Mocks used appropriately (SMTP connections)
- [ ] No hardcoded values (use fixtures or constants)

**Medium Issues** (can defer):
- 🟡 **Tests don't follow AAA pattern**
- 🟡 **Test names not descriptive**
- 🟡 **Tests not isolated (order-dependent)**

---

### Stage 3 Summary

**TDD Compliance Review Result**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: [List any critical issues]

**Test Coverage**: XX%

---

## Stage 4: Security Review ⚠️ CRITICAL (HIGHEST PRIORITY FOR F021)

### 4.1 Security Scan

**Commands to Run**:
```bash
# Run Bandit security scanner
cd backend
bandit -r app/ -f json -o bandit_report.json

# Show high/critical issues only
bandit -r app/ -ll
```

**Checklist**:
- [ ] Bandit scan executed
- [ ] No CRITICAL severity issues
- [ ] No HIGH severity issues
- [ ] Medium/Low issues documented and justified (if any)

**Critical Issues** (FAIL if any found):
- ❌ **Bandit reports CRITICAL severity issues**

**High Issues** (should fix):
- 🟠 **Bandit reports HIGH severity issues**

---

### 4.2 SMTP Credentials Security ⚠️ **CRITICAL FOR F021**

**Commands to Run**:
```bash
# Search for hardcoded SMTP credentials
rg "(smtp.*password|smtp.*username).*=.*['\"]" backend/ --iglob "!*.md"

# Check environment variable usage
rg "settings\.SMTP|os\.getenv\(.*SMTP" backend/

# Verify .env not committed
git log --all --full-history -- ".env"
```

**Checklist**:
- [ ] SMTP host loaded from environment (settings.SMTP_HOST)
- [ ] SMTP port loaded from environment (settings.SMTP_PORT)
- [ ] SMTP username loaded from environment (settings.SMTP_USERNAME)
- [ ] SMTP password loaded from environment (settings.SMTP_PASSWORD)
- [ ] No hardcoded SMTP credentials anywhere
- [ ] `.env` file NOT committed to git
- [ ] `.env.example` updated with SMTP variables (placeholders only)

**Critical Issues** (FAIL if any found):
- ❌ **Hardcoded SMTP password found**
- ❌ **Hardcoded SMTP username found**
- ❌ **`.env` file committed to git with real credentials**
- ❌ **SMTP credentials in code instead of environment**

---

### 4.3 Token Security ⚠️ **CRITICAL FOR F021**

**Commands to Run**:
```bash
# Search for token generation
rg "verification_token.*=" backend/app/

# Verify secrets.token_urlsafe usage
rg "secrets\.token" backend/app/

# Check for weak random generation
rg "random\.randint|random\.choice" backend/app/ | grep -i token
```

**Checklist**:
- [ ] Tokens generated with `secrets.token_urlsafe(32)` or stronger
- [ ] No weak random generation (random.randint, random.choice)
- [ ] Tokens stored with UNIQUE constraint in database
- [ ] Tokens have expiry time set (24 hours)
- [ ] Expired tokens rejected

**Critical Issues** (FAIL if any found):
- ❌ **Weak token generation (not using secrets module)**
- ❌ **Tokens generated with random.randint or similar**
- ❌ **Tokens stored without UNIQUE constraint**
- ❌ **Tokens don't expire (missing expiry check)**

---

### 4.4 Rate Limiting ⚠️ **CRITICAL FOR F021**

**Commands to Run**:
```bash
# Check rate limiting on resend endpoint
rg "@limiter\.limit" backend/app/api/

# Verify rate limiter configuration
rg "Limiter|RateLimiter" backend/app/
```

**Checklist**:
- [ ] Resend endpoint has rate limit decorator
- [ ] Rate limit is 3 per hour (or stricter)
- [ ] Rate limit returns 429 status code
- [ ] Rate limit is per-user (not global)

**Critical Issues** (FAIL if any found):
- ❌ **No rate limiting on resend endpoint**
- ❌ **Rate limit too permissive (> 3 per hour)**

**High Issues** (should fix):
- 🟠 **Rate limit is global instead of per-user**

---

### 4.5 Verification Enforcement ⚠️ **CRITICAL FOR F021**

**Commands to Run**:
```bash
# Check verification enforcement on protected endpoints
rg "is_verified" backend/app/api/

# Find podcast creation endpoint
rg "@router\.post.*podcasts" backend/app/api/ -A 10

# Check if verification is required
rg "raise HTTPException.*403.*verif" backend/app/api/
```

**Checklist**:
- [ ] Podcast creation endpoint checks `user.is_verified`
- [ ] Unverified users get 403 error
- [ ] Error message is clear: "Email verification required"
- [ ] Other protected endpoints check verification (if applicable)

**Critical Issues** (FAIL if any found):
- ❌ **Podcast creation endpoint does NOT check is_verified**
- ❌ **Unverified users can create podcasts (verification not enforced)**

---

### 4.6 Email Template Security

**Commands to Run**:
```bash
# Check email template for XSS risks
cat backend/app/templates/email/verification_email.html

# Verify template doesn't render user input unsafely
rg "safe|escape" backend/app/templates/email/
```

**Checklist**:
- [ ] Email template uses Jinja2 autoescaping
- [ ] User input (name) is escaped automatically
- [ ] Verification URL is properly constructed (no injection risk)
- [ ] No user-controlled HTML rendering

**High Issues** (should fix):
- 🟠 **User input rendered without escaping**

---

### 4.7 Manual Email Security Test ⚠️ **CRITICAL FOR F021**

**Manual Test Required**:
```bash
# Send test email
python backend/scripts/test_smtp.py

# Check inbox for email
# Verify:
# 1. Email is received
# 2. Verification link works
# 3. Token is in URL (not in email body)
# 4. Link expires after 24 hours
# 5. Email looks professional (no broken layout)
```

**Checklist**:
- [ ] Test email sent successfully
- [ ] Test email received in inbox (not spam)
- [ ] Verification link works when clicked
- [ ] Token is cryptographically secure (long, random)
- [ ] Email layout is responsive (mobile-friendly)
- [ ] Email contains correct expiry time (24 hours)

**Critical Issues** (FAIL if any found):
- ❌ **Email not received** (SMTP configuration broken)
- ❌ **Verification link doesn't work**
- ❌ **Token visible in email body** (security risk)

**High Issues** (should fix):
- 🟠 **Email goes to spam folder**
- 🟠 **Email layout broken on mobile**

---

### Stage 4 Summary

**Security Review Result**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: [List any critical issues]

**High Issues Found**: [List any high issues]

**Manual Email Test**: [ ] PASSED  [ ] FAILED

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
- [ ] Ruff check passes (no errors)
- [ ] MyPy check passes (no errors)
- [ ] Code follows PEP 8 style guidelines
- [ ] Type hints present on all functions

**Medium Issues** (can defer):
- 🟡 **Linting errors found**
- 🟡 **Type hints missing**

---

### 5.2 Code Structure

**Manual Review**: Examine email service code organization

**Checklist**:
- [ ] Email service in separate module (`app/services/email_service.py`)
- [ ] Token generation in utility function
- [ ] Email templates in `app/templates/email/`
- [ ] Configuration in `app/core/config.py`
- [ ] Functions are small and focused (< 50 lines ideally)
- [ ] No code duplication
- [ ] Clear separation of concerns (service/API layers)

**Medium Issues** (can defer):
- 🟡 **Code duplication found**
- 🟡 **Functions too long (> 100 lines)**
- 🟡 **Poor separation of concerns**

---

### 5.3 Documentation

**Manual Review**: Check code comments and docstrings

**Checklist**:
- [ ] EmailService class has docstring
- [ ] send_verification_email() has Google-style docstring
- [ ] Token generation function has docstring
- [ ] Complex SMTP logic has explanatory comments
- [ ] No commented-out code
- [ ] No TODO comments in production code

**Medium Issues** (can defer):
- 🟡 **Missing docstrings**
- 🟡 **Commented-out code found**
- 🟡 **TODO comments in production code**

---

### Stage 5 Summary

**Code Quality Review Result**: [ ] PASS  [ ] ACCEPTABLE  [ ] NEEDS IMPROVEMENT

**Medium Issues Found**: [List any medium issues]

---

## Stage 6: Performance Review 📊 MEDIUM

### 6.1 Email Sending Performance

**Manual Review**: Check email service implementation

**Checklist**:
- [ ] SMTP connections use async (aiosmtplib, not smtplib)
- [ ] SMTP connections don't block event loop
- [ ] Email sending has timeout (prevents hanging)
- [ ] Batch sending not implemented (1 email per verification is OK)

**Medium Issues** (can defer):
- 🟡 **Using synchronous smtplib (blocks event loop)**
- 🟡 **No timeout on SMTP connection**

---

### 6.2 Database Query Performance

**Manual Review**: Check verification queries

**Commands to Run**:
```bash
# Find verification queries
rg "select.*verification_token|where.*is_verified" backend/app/ -A 3
```

**Checklist**:
- [ ] Query by verification_token uses UNIQUE index
- [ ] Query by is_verified doesn't cause full table scan
- [ ] No N+1 queries in verification flow

**High Issues** (should fix):
- 🟠 **Missing index on verification_token**

**Medium Issues** (can defer):
- 🟡 **Inefficient query structure**

---

### Stage 6 Summary

**Performance Review Result**: [ ] GOOD  [ ] ACCEPTABLE  [ ] NEEDS OPTIMIZATION

**Performance Issues Found**: [List any performance issues]

---

## Final Review Decision

### Review Summary

**Stage 1: Database Changes**: [ ] PASS  [ ] FAIL  [ ] N/A

**Stage 2: API Alignment**: [ ] PASS  [ ] FAIL

**Stage 3: TDD Compliance**: [ ] PASS  [ ] FAIL

**Stage 4: Security**: [ ] PASS  [ ] FAIL

**Stage 5: Code Quality**: [ ] PASS  [ ] ACCEPTABLE  [ ] NEEDS IMPROVEMENT

**Stage 6: Performance**: [ ] GOOD  [ ] ACCEPTABLE  [ ] NEEDS OPTIMIZATION

---

### Issues Found

**CRITICAL Issues** (must fix before merge):
1. [Issue description]
2. [Issue description]

**HIGH Issues** (should fix before merge):
1. [Issue description]
2. [Issue description]

**MEDIUM Issues** (can defer to follow-up):
1. [Issue description]
2. [Issue description]

**LOW Issues** (nice to have):
1. [Issue description]
2. [Issue description]

---

### PASS/FAIL Decision

**Decision Criteria**:
- **PASS**: Zero CRITICAL issues + Zero HIGH issues + Manual email test PASSED
- **FAIL**: Any CRITICAL or unresolved HIGH issues OR manual email test FAILED

**FINAL DECISION**: [ ] ✅ PASS  [ ] ❌ FAIL

**Justification**: [Explain why PASS or FAIL]

---

## Output: Code Review Report

Generate a comprehensive code review report:

**File**: `docs/reports/F021-code-review-report.md`
**Template**: Use `docs/reports/template/Code-Review-Report-Template.md`

**Report Must Include**:
- Review summary (all stages)
- Issues found (categorized by severity)
- PASS/FAIL decision
- Manual email test results (email received? link worked?)
- Recommendations for next steps
- Verification commands used
- Test coverage results
- Security scan results
- SMTP configuration verified

---

## If Review FAILS

If the review results in **FAIL**, the most likely issues for F021 are:

**Common F021 Failures**:
1. **SMTP not configured** → Email not sent/received
2. **Hardcoded credentials** → Security violation
3. **Weak token generation** → Not using secrets module
4. **No rate limiting** → Resend endpoint vulnerable to abuse
5. **Verification not enforced** → Unverified users can create podcasts
6. **No test coverage** → Email service not tested

**Next Steps**:
1. **Launch Fixer Agent** to resolve CRITICAL and HIGH issues
2. **Provide Code Review Report** to Fixer Agent
3. **Re-run Code Review** after fixes are applied

---

## If Review PASSES

If the review results in **PASS**:

1. **Generate Final Code Review Report** with PASS status
2. **Code is ready for merge** (pending human approval if needed)
3. **Email verification is live** - unverified users will be blocked
4. **Monitor email delivery** for first few days

---

**Review Prompt End**
