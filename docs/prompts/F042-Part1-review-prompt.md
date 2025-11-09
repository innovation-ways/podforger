# Code Review Prompt: F042-Part1 - Email Notification Service & Templates

**Feature ID**: F042-Part1
**Design Document**: `docs/design/F042-Part1-Email-Service-Templates.md`
**Implementation Report**: `docs/reports/F042-Part1-implementation-report.md`
**Target Agent**: AI Code Reviewer Agent
**Created**: 2025-11-09

---

## Mission

You are an **AI Code Reviewer Agent** tasked with reviewing the implementation of:

**Feature**: Email Notification Service & Templates (F042-Part1)
**Design Document**: `docs/design/F042-Part1-Email-Service-Templates.md`

Your mission is to thoroughly review the implementation against the design document and PodForger quality standards, then generate a comprehensive code review report with a **PASS or FAIL** decision.

---

## Instructions

### 1. Read and Understand

**FIRST**: Read these documents completely:

**Required Reading**:
- [x] Design document: `docs/design/F042-Part1-Email-Service-Templates.md`
- [x] Implementation report: `docs/reports/F042-Part1-implementation-report.md`
- [x] `docs/AI_DEVELOPMENT_GUIDELINE.md` (review standards)
- [x] `CLAUDE.md` (PodForger coding guidelines)

**Understand**:
- What was supposed to be implemented? → Email notification service with templates
- What was actually implemented (per implementation report)? → Check report
- What are the critical verification points? → Test coverage, template rendering, preference checking, SMTP sending
- What are the acceptance criteria? → 85%+ coverage, 70 tests passing, no DB/API changes

---

### 2. Review Process

You will review the code in **5 stages** (Stage 1 & 2 skipped - no DB or API changes):

```
Stage 1: Database Changes Verification ⚠️ N/A (No DB changes in Part 1)
Stage 2: API Endpoint Alignment ⚠️ N/A (No API endpoints in Part 1)
Stage 3: TDD Compliance ⚠️ CRITICAL
Stage 4: Security Review ⚠️ HIGH
Stage 5: Code Quality Review 📊 MEDIUM
```

For each stage, you will:
1. Run verification commands
2. Check against checklists
3. Document findings with severity levels
4. Make PASS/FAIL determination

---

## Stage 1: Database Changes Verification ⚠️ N/A

### 1.1 Check If Database Changes Were Expected

**Question**: Does the design document (Section 2) indicate database schema changes?

- [ ] **NO** - No database changes expected → ✅ **SKIP TO STAGE 3**

**Verification**:
```bash
# Verify no migrations created
git status backend/alembic/versions/ | grep "F042"
# Should return nothing

# Verify docs/db_datamodel.md not modified
git diff docs/db_datamodel.md
# Should show no changes
```

**Expected**: No database changes (Part 1 uses existing tables only).

---

## Stage 2: API Endpoint Alignment Verification ⚠️ N/A

### 2.1 Check If API Changes Were Expected

**Question**: Does the design document (Section 3) indicate API endpoint changes?

- [ ] **NO** - No API changes expected → ✅ **SKIP TO STAGE 3**

**Verification**:
```bash
# Verify no new endpoints in service file
rg "@router\.(get|post|put|patch|delete)" backend/app/services/email_notification_service.py
# Should return nothing (service, not API)

# Verify docs/api-design.md not modified
git diff docs/api-design.md
# Should show no changes
```

**Expected**: No API endpoints (Part 1 is internal service only).

---

## Stage 3: TDD Compliance Verification ⚠️ CRITICAL

### 3.1 Test Existence Verification

**Commands to Run**:
```bash
# Find all test files for this feature
ls -la backend/tests/unit/services/test_email_notification_service.py
ls -la backend/tests/unit/templates/test_email_templates.py
ls -la backend/tests/integration/services/test_email_notification_integration.py

# Count test cases
pytest --collect-only backend/tests/unit/services/test_email_notification_service.py | grep "test_"
pytest --collect-only backend/tests/unit/templates/test_email_templates.py | grep "test_"
pytest --collect-only backend/tests/integration/services/test_email_notification_integration.py | grep "test_"
```

**Checklist**:
- [ ] `test_email_notification_service.py` exists with 50 tests
- [ ] `test_email_templates.py` exists with 10 tests
- [ ] `test_email_notification_integration.py` exists with 10 tests
- [ ] **Total: 70 tests** (matches design doc Section 5)
- [ ] Tests cover service initialization (5 tests)
- [ ] Tests cover episode complete email (25 tests)
- [ ] Tests cover episode error email (12 tests)
- [ ] Tests cover edge cases (5 tests)
- [ ] Tests cover logging (3 tests)
- [ ] Tests cover template rendering (10 tests)
- [ ] Tests cover database integration (10 tests)

**Critical Issues** (FAIL if any found):
- ❌ **Fewer than 70 tests implemented**
- ❌ **Tests missing for critical functionality** (e.g., no preference checking tests)
- ❌ **No template tests**

---

### 3.2 Test Execution Verification

**Commands to Run**:
```bash
# Run all tests
cd backend
pytest tests/unit/services/test_email_notification_service.py \
       tests/unit/templates/test_email_templates.py \
       tests/integration/services/test_email_notification_integration.py \
       -v

# Check for skipped tests
pytest -v | grep "SKIPPED"

# Check for test failures
pytest -v | grep "FAILED"
```

**Checklist**:
- [ ] All 70 tests pass (100% pass rate)
- [ ] No skipped tests (unless explicitly justified)
- [ ] No test failures
- [ ] Tests execute quickly (< 60 seconds total)

**Critical Issues** (FAIL if any found):
- ❌ **Any tests failing**
- ❌ **Tests skipped without justification**

---

### 3.3 Test Coverage Verification

**Commands to Run**:
```bash
# Run coverage analysis
cd backend
pytest tests/unit/services/test_email_notification_service.py \
       tests/unit/templates/test_email_templates.py \
       tests/integration/services/test_email_notification_integration.py \
       --cov=backend/app/services/email_notification_service \
       --cov-report=term-missing \
       --cov-report=html

# Check overall coverage percentage
pytest --cov=backend/app/services/email_notification_service --cov-report=term | grep "TOTAL"
```

**Checklist**:
- [ ] Overall test coverage ≥ 85%
- [ ] `email_notification_service.py` coverage ≥ 85%
- [ ] All critical methods covered (send_episode_complete_email, send_episode_error_email)
- [ ] Preference checking logic covered
- [ ] Template rendering logic covered
- [ ] SMTP sending logic covered (mocked)
- [ ] Error handling covered (SMTP failures, missing user, missing episode)

**Critical Issues** (FAIL if any found):
- ❌ **Test coverage < 85%**
- ❌ **Critical code paths not tested** (e.g., preference checking not covered)

**Coverage Analysis**:
```
Expected Coverage Report:
Name                                              Stmts   Miss  Cover   Missing
-------------------------------------------------------------------------------
backend/app/services/email_notification_service.py  XXX     XX    XX%   [lines]
-------------------------------------------------------------------------------
TOTAL                                               XXX     XX    ≥85%
```

- Overall Coverage: ___%
- Uncovered Lines: [List any uncovered lines]

---

### 3.4 Test Quality Review

**Manual Review**: Read test code for quality

**Files to Review**:
- `backend/tests/unit/services/test_email_notification_service.py`
- `backend/tests/unit/templates/test_email_templates.py`
- `backend/tests/integration/services/test_email_notification_integration.py`

**Checklist**:
- [ ] Tests follow AAA pattern (Arrange, Act, Assert)
- [ ] Tests are isolated (don't depend on each other)
- [ ] Tests use descriptive names (`test_send_episode_complete_email_checks_user_preferences`)
- [ ] Tests cover happy path AND error cases
- [ ] Mocks used appropriately (database, SMTP)
- [ ] No hardcoded values (use fixtures or constants)
- [ ] Tests include docstrings explaining what they test

**Medium Issues** (can defer):
- 🟡 **Tests don't follow AAA pattern consistently**
- 🟡 **Test names not sufficiently descriptive**
- 🟡 **Tests not isolated (order-dependent)**

---

### Stage 3 Summary

**TDD Compliance Review Result**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: [List any critical issues]

**Test Coverage**: ___% (target: ≥85%)

---

## Stage 4: Security Review ⚠️ HIGH

### 4.1 Security Scan

**Commands to Run**:
```bash
# Run Bandit security scanner
cd backend
bandit -r app/services/email_notification_service.py -f json -o bandit_report.json

# Show high/critical issues only
bandit -r app/services/email_notification_service.py -ll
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

### 4.2 Secrets Management

**Commands to Run**:
```bash
# Search for hardcoded secrets
rg "(smtp_username|smtp_password|api_key|secret|token).*=.*['\"][^{]" backend/app/services/email_notification_service.py

# Check environment variable usage
rg "os\.getenv" backend/app/services/email_notification_service.py
```

**Checklist**:
- [ ] No hardcoded SMTP credentials
- [ ] No hardcoded API keys
- [ ] No hardcoded passwords
- [ ] Secrets loaded from environment variables
- [ ] `.env` file not committed to git

**Critical Issues** (FAIL if any found):
- ❌ **Hardcoded SMTP password or credentials found**
- ❌ **`.env` file committed to git**

**Example Secure Code** (verify implementation matches):
```python
# GOOD: Load from environment
self.smtp_password = smtp_password or os.getenv("SMTP_PASSWORD")

# BAD: Hardcoded secret
self.smtp_password = "hardcoded_password"  # ❌ NEVER DO THIS
```

---

### 4.3 Email Content Security

**Manual Review**: Check template rendering and content

**Commands to Run**:
```bash
# Check templates for auto-escaping
cat backend/app/templates/emails/episode_complete.html | grep "{{"
cat backend/app/templates/emails/episode_error.html | grep "{{"

# Verify no JavaScript in templates
rg "<script" backend/app/templates/emails/
rg "javascript:" backend/app/templates/emails/
```

**Checklist**:
- [ ] Templates use `{{ variable }}` (Jinja2 auto-escapes)
- [ ] No raw HTML insertion (`{{ variable | safe }}` should be avoided)
- [ ] No JavaScript in email templates
- [ ] No user-generated content rendered without sanitization
- [ ] Only database-sourced content (podcast/episode titles)

**High Issues** (should fix):
- 🟠 **Template uses `| safe` filter with user content** (XSS risk)
- 🟠 **JavaScript found in email templates**

---

### 4.4 SMTP Security

**Manual Review**: Check SMTP configuration

**Commands to Run**:
```bash
# Check SMTP connection code
rg "aiosmtplib.SMTP" backend/app/services/email_notification_service.py -A 5

# Check TLS usage
rg "use_tls|start_tls" backend/app/services/email_notification_service.py
```

**Checklist**:
- [ ] SMTP uses TLS (port 587 or `use_tls=True`)
- [ ] SMTP credentials not logged
- [ ] SMTP errors caught and logged (no sensitive data in logs)

**High Issues** (should fix):
- 🟠 **SMTP not using TLS** (unencrypted connection)
- 🟠 **SMTP credentials logged** (security leak)

---

### Stage 4 Summary

**Security Review Result**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: [List any critical issues]

**High Issues Found**: [List any high issues]

---

## Stage 5: Code Quality Review 📊 MEDIUM

### 5.1 Linting

**Commands to Run**:
```bash
# Run Ruff linter
cd backend
ruff check app/services/email_notification_service.py

# Run MyPy type checker
mypy app/services/email_notification_service.py
```

**Checklist**:
- [ ] Ruff check passes (no errors)
- [ ] MyPy check passes (no errors)
- [ ] Code follows PEP 8 style guidelines
- [ ] Type hints present on all functions
- [ ] Return types specified

**Medium Issues** (can defer):
- 🟡 **Linting errors found** (code style issues)
- 🟡 **Type hints missing on some functions**

---

### 5.2 Code Structure

**Manual Review**: Examine code organization

**File to Review**: `backend/app/services/email_notification_service.py`

**Checklist**:
- [ ] Class well-organized (init, public methods, private methods)
- [ ] Functions are small and focused (< 50 lines ideally)
- [ ] No code duplication (DRY principle)
- [ ] Clear separation of concerns (preference checking, data fetching, rendering, sending)
- [ ] Clear naming conventions followed (snake_case, descriptive names)
- [ ] Private methods prefixed with underscore (`_check_user_preferences`)

**Medium Issues** (can defer):
- 🟡 **Code duplication found** (repeated logic in multiple methods)
- 🟡 **Functions too long** (> 100 lines)
- 🟡 **Poor separation of concerns** (one method doing too much)

---

### 5.3 Documentation

**Manual Review**: Check docstrings and comments

**Commands to Run**:
```bash
# Check docstrings on public methods
rg "def (send_|__init__)" backend/app/services/email_notification_service.py -A 15
```

**Checklist**:
- [ ] All public functions have docstrings
- [ ] Docstrings follow Google style
- [ ] Args, Returns, Raises documented
- [ ] Example usage provided in docstrings
- [ ] Complex logic has explanatory comments
- [ ] No commented-out code
- [ ] No TODO comments in production code

**Medium Issues** (can defer):
- 🟡 **Missing docstrings on public methods**
- 🟡 **Commented-out code found**
- 🟡 **TODO comments in production code**

---

### 5.4 Template Quality

**Manual Review**: Check email templates

**Files to Review**:
- `backend/app/templates/emails/episode_complete.html`
- `backend/app/templates/emails/episode_error.html`

**Checklist**:
- [ ] Templates are mobile-responsive (viewport meta tag, responsive CSS)
- [ ] Templates include all required variables (see design doc Section 6)
- [ ] Templates have consistent branding (PodForger colors, logo)
- [ ] Templates include unsubscribe link
- [ ] HTML is well-formed (no unclosed tags)
- [ ] Templates tested in template tests

**Medium Issues** (can defer):
- 🟡 **Templates not mobile-responsive** (no viewport tag)
- 🟡 **Missing required variables** (e.g., no unsubscribe link)
- 🟡 **Poor HTML structure** (unclosed tags, invalid HTML)

---

### Stage 5 Summary

**Code Quality Review Result**: [ ] PASS  [ ] ACCEPTABLE  [ ] NEEDS IMPROVEMENT

**Medium Issues Found**: [List any medium issues]

---

## Final Review Decision

### Review Summary

**Stage 1: Database Changes**: ✅ N/A (No DB changes in Part 1)

**Stage 2: API Alignment**: ✅ N/A (No API endpoints in Part 1)

**Stage 3: TDD Compliance**: [ ] PASS  [ ] FAIL

**Stage 4: Security**: [ ] PASS  [ ] FAIL

**Stage 5: Code Quality**: [ ] PASS  [ ] ACCEPTABLE  [ ] NEEDS IMPROVEMENT

---

### Issues Found

**CRITICAL Issues** (must fix before merge):
1. [Issue description, if any]
2. [Issue description, if any]

**HIGH Issues** (should fix before merge):
1. [Issue description, if any]
2. [Issue description, if any]

**MEDIUM Issues** (can defer to follow-up):
1. [Issue description, if any]
2. [Issue description, if any]

**LOW Issues** (nice to have):
1. [Issue description, if any]
2. [Issue description, if any]

---

### PASS/FAIL Decision

**Decision Criteria**:
- **PASS**: Zero CRITICAL issues + Zero HIGH issues
- **FAIL**: Any CRITICAL or unresolved HIGH issues

**FINAL DECISION**: [ ] ✅ PASS  [ ] ❌ FAIL

**Justification**: [Explain why PASS or FAIL]

**Example PASS Justification**:
```
✅ PASS

All critical requirements met:
- 70 tests written and passing (100% pass rate)
- Test coverage 87% (exceeds 85% target)
- No database or API changes (as expected)
- No linting errors (ruff, mypy clean)
- No security issues (bandit clean, no hardcoded secrets)
- Templates well-formed and mobile-responsive
- Code quality excellent (clear structure, good documentation)

Ready for Part 2 integration.
```

**Example FAIL Justification**:
```
❌ FAIL

CRITICAL Issues found:
1. Test coverage only 72% (below 85% threshold)
   - send_episode_error_email method not tested
   - _check_user_preferences method missing coverage
2. Hardcoded SMTP password found in line 45
   - Must use os.getenv("SMTP_PASSWORD")

Must fix CRITICAL issues before proceeding to Part 2.
```

---

## Output: Code Review Report

Generate a comprehensive code review report:

**File**: `docs/reports/F042-Part1-code-review-report.md`

**Report Must Include**:
- Review summary (all stages)
- Issues found (categorized by severity)
- PASS/FAIL decision with justification
- Recommendations for next steps
- Verification commands used
- Test coverage results (percentage + uncovered lines)
- Security scan results (bandit output)

**Template**:
```markdown
# Code Review Report: F042-Part1 - Email Notification Service & Templates

**Feature ID**: F042-Part1
**Reviewed By**: AI Code Reviewer Agent
**Date**: 2025-11-09
**Status**: [PASS / FAIL]

## Summary

[Brief summary of review findings]

## Stage 1: Database Changes - N/A

No database changes expected or found. ✅

## Stage 2: API Alignment - N/A

No API endpoints expected or found. ✅

## Stage 3: TDD Compliance - [PASS / FAIL]

### Tests Written
- Unit tests: 50 tests
- Integration tests: 10 tests
- Template tests: 10 tests
- **Total: 70 tests**

### Test Results
- Pass rate: XX% (XXX/70 passed)
- Coverage: XX% (target: ≥85%)

### Uncovered Lines
[List any uncovered lines or sections]

## Stage 4: Security - [PASS / FAIL]

### Bandit Scan
- CRITICAL issues: [count]
- HIGH issues: [count]
- MEDIUM issues: [count]

### Secrets Check
- Hardcoded secrets: [found / not found]
- Environment variables: [correctly used / not used]

## Stage 5: Code Quality - [PASS / ACCEPTABLE / NEEDS IMPROVEMENT]

### Linting
- Ruff: [clean / errors found]
- MyPy: [clean / errors found]

### Code Structure
- Organization: [good / needs improvement]
- Documentation: [complete / incomplete]

## Issues Found

### CRITICAL (must fix)
1. [Issue description]

### HIGH (should fix)
1. [Issue description]

### MEDIUM (can defer)
1. [Issue description]

### LOW (nice to have)
1. [Issue description]

## Final Decision

**DECISION**: [✅ PASS / ❌ FAIL]

**Justification**: [Explain decision]

## Recommendations

[What should happen next - merge if PASS, fix issues if FAIL]

## Next Steps

- If PASS: Proceed to F042-Part2 (Worker Integration)
- If FAIL: Launch Fixer Agent to resolve CRITICAL/HIGH issues
```

---

## If Review FAILS

If the review results in **FAIL**, the next step is:

1. **Launch Fixer Agent** to resolve CRITICAL and HIGH issues
2. **Provide Code Review Report** to Fixer Agent (with issue list)
3. **Re-run Code Review** after fixes are applied

---

## If Review PASSES

If the review results in **PASS**:

1. **Generate Final Code Review Report** with PASS status
2. **Code is ready for Part 2** (F042-Part2: Worker Integration)
3. **Merge to feature branch** (pending human approval if needed)

---

**Review Prompt End**
