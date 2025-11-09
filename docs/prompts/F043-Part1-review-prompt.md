# Code Review Prompt: F043-Part1 - Email Infrastructure

**Feature**: F043-Part1 - Email Infrastructure (Database Schema & Email Service)
**Design Document**: `docs/design/F043-Part1-Email-Infrastructure.md`
**Implementation Prompt**: `docs/prompts/F043-Part1-implementation-prompt.md`
**Reviewer Agent**: Code Review Expert
**Review Type**: Comprehensive 7-Stage Review

---

## Your Mission

You are conducting a comprehensive code review of the Email Infrastructure implementation (F043-Part1). Your review must be systematic, thorough, and identify issues before they reach production.

Follow the **7-stage review process** exactly as documented in `docs/AI_DEVELOPMENT_GUIDELINE.md`.

---

## Review Stages

### Stage 1: Design Compliance Review (30 minutes)

**Objective**: Verify implementation matches design document exactly.

**Checklist**:
- [ ] Database schema matches `docs/design/F043-Part1-Email-Infrastructure.md`
  - [ ] `email_logs` table has all 15 columns
  - [ ] All indexes created (5 indexes)
  - [ ] All CHECK constraints present (3 constraints)
  - [ ] Foreign key to `users` table with ON DELETE SET NULL
  - [ ] Trigger for `updated_at` auto-update
- [ ] EmailService implements all required methods
  - [ ] `send_email()` method
  - [ ] `_send_smtp()` private method
  - [ ] `_check_user_preferences()` method
  - [ ] SMTP connection pooling (if applicable)
- [ ] EmailTemplateService implements template rendering
  - [ ] Jinja2 template engine configured
  - [ ] Template caching implemented
  - [ ] HTML + plaintext generation
  - [ ] Variable substitution working
- [ ] Email templates created
  - [ ] `welcome.html` and `welcome.txt`
  - [ ] `password_reset.html` and `password_reset.txt`
  - [ ] `episode_complete.html` and `episode_complete.txt`
  - [ ] `episode_failed.html` and `episode_failed.txt`
  - [ ] Base template with header/footer
  - [ ] Unsubscribe link in all templates
- [ ] Admin API endpoints implemented
  - [ ] POST `/api/v1/admin/emails/preview`
  - [ ] POST `/api/v1/admin/emails/send-test`
  - [ ] GET `/api/v1/admin/emails/logs`
  - [ ] Admin-only authentication

**Verification**:
```bash
# Check migration file exists
ls -la backend/alembic/versions/*f043_part1*.py

# Check model file
cat backend/app/models/email_log.py

# Check service files
cat backend/app/services/email_service.py
cat backend/app/services/email_template_service.py

# Check templates
ls -R backend/app/templates/emails/
```

**Output**: Document any deviations from design doc.

---

### Stage 2: Test Coverage & TDD Verification (45 minutes)

**Objective**: Verify TDD was followed and coverage meets requirements.

**Checklist**:
- [ ] Test coverage ≥ 85% for email_service.py
- [ ] Test coverage ≥ 85% for email_template_service.py
- [ ] Tests written BEFORE implementation (check git history)
- [ ] All test categories implemented:
  - [ ] Email service initialization tests (4+ tests)
  - [ ] Email sending tests (6+ tests)
  - [ ] Template rendering tests (6+ tests)
  - [ ] Retry logic tests (4+ tests)
  - [ ] Error handling tests (5+ tests)
  - [ ] User preference tests (4+ tests)
  - [ ] Unsubscribe link tests (1+ test)
- [ ] Integration tests implemented (15+ tests)
- [ ] Migration tests implemented (4+ tests)
- [ ] Template tests implemented (10+ tests)

**Verification**:
```bash
# Run coverage report
pytest --cov=backend/app/services/email_service --cov=backend/app/services/email_template_service --cov-report=term-missing --cov-report=html

# Check git history for TDD discipline
git log --oneline --name-status | grep -E "(test_email|email_service.py)"

# Run all tests
pytest backend/tests/ -v --tb=short
```

**Coverage Requirements**:
- Minimum 85% line coverage
- Minimum 80% branch coverage
- No untested critical paths (email sending, SMTP errors, template rendering)

**Output**: Coverage report + list of untested code paths.

---

### Stage 3: Security Audit (60 minutes)

**Objective**: Identify security vulnerabilities (OWASP Top 10, email-specific).

**Security Checklist**:

**3.1 SMTP Security**:
- [ ] SMTP credentials from environment variables (not hardcoded)
- [ ] SMTP uses TLS/SSL (verify `smtp_use_tls=True`)
- [ ] SMTP credentials not logged
- [ ] SMTP timeout configured (prevent hanging connections)

**3.2 Email Injection Prevention**:
- [ ] Recipient email validated (regex or library)
- [ ] Subject sanitized (no newlines, no control characters)
- [ ] Template variables escaped in Jinja2 (`|e` filter)
- [ ] No user-controlled headers (From, Reply-To, etc.)

**3.3 Template Security**:
- [ ] Jinja2 autoescape enabled
- [ ] User input sanitized before template rendering
- [ ] No `safe` filter on user-provided content
- [ ] No `eval()` or `exec()` in templates

**3.4 Privacy & Data Protection**:
- [ ] Email logs do not store email content (just metadata)
- [ ] Sensitive data not in template_variables (passwords, tokens)
- [ ] Unsubscribe token cryptographically secure
- [ ] Email addresses not exposed in logs

**3.5 CAN-SPAM Compliance**:
- [ ] Every email has unsubscribe link
- [ ] Company physical address in footer
- [ ] Accurate From/Subject lines
- [ ] Honor unsubscribe within 10 days

**Verification**:
```bash
# Security scan
bandit -r backend/app/services/email_service.py -f json

# Check for secrets in code
git secrets --scan backend/app/services/email_service.py

# Check environment variable usage
grep -n "settings.SMTP" backend/app/services/email_service.py
```

**Output**: Security issue list with severity (Critical/High/Medium/Low).

---

### Stage 4: Code Quality & Best Practices (45 minutes)

**Objective**: Ensure code follows PodForger conventions and Python best practices.

**Checklist**:

**4.1 Code Style**:
- [ ] Follows Python PEP 8 (ruff clean)
- [ ] Snake_case for functions/variables
- [ ] Type hints on all public methods
- [ ] Docstrings on all public methods (Google style)
- [ ] No commented-out code
- [ ] No TODO comments

**4.2 Error Handling**:
- [ ] SMTP errors caught and logged
- [ ] Template rendering errors caught
- [ ] Database errors handled gracefully
- [ ] No bare `except:` clauses
- [ ] Specific exceptions raised with clear messages

**4.3 Logging**:
- [ ] Structured logging (structlog)
- [ ] Appropriate log levels (DEBUG, INFO, WARNING, ERROR)
- [ ] No sensitive data in logs
- [ ] Correlation IDs included (if applicable)

**4.4 Performance**:
- [ ] SMTP connection pooling implemented (or justified why not)
- [ ] Template caching implemented
- [ ] No N+1 database queries
- [ ] Async/await used correctly

**4.5 Maintainability**:
- [ ] Functions < 50 lines (single responsibility)
- [ ] No magic numbers (use constants)
- [ ] Clear variable names
- [ ] No duplicated code

**Verification**:
```bash
# Linting
ruff check backend/app/services/email_service.py
ruff format --check backend/app/services/email_service.py

# Type checking
mypy backend/app/services/email_service.py --strict

# Complexity check
radon cc backend/app/services/email_service.py -a -nb
```

**Output**: Code quality issues + refactoring suggestions.

---

### Stage 5: Performance & Scalability Review (30 minutes)

**Objective**: Verify performance requirements met.

**Performance Checklist**:
- [ ] Email send latency < 2 seconds (P95)
- [ ] Template rendering < 100ms (P95)
- [ ] SMTP connection < 500ms (P95)
- [ ] Database writes < 50ms
- [ ] Can handle 100+ emails/minute

**Load Testing**:
```python
# Create load test script
import asyncio
import time

async def send_100_emails():
    start = time.time()
    tasks = [email_service.send_email(...) for _ in range(100)]
    await asyncio.gather(*tasks)
    duration = time.time() - start
    print(f"Sent 100 emails in {duration:.2f}s ({100/duration:.1f} emails/sec)")

asyncio.run(send_100_emails())
```

**Profiling**:
```bash
# Profile email sending
python -m cProfile -o email_service.prof backend/app/services/email_service.py
```

**Output**: Performance metrics + bottleneck analysis.

---

### Stage 6: Integration & Edge Case Testing (45 minutes)

**Objective**: Verify system works end-to-end with edge cases.

**Integration Tests**:
- [ ] Send email with valid SMTP credentials → email received
- [ ] Send email with invalid SMTP credentials → error logged, retry scheduled
- [ ] Send email to user with preferences disabled → email skipped
- [ ] Send email with missing template → error caught
- [ ] Send 100 emails concurrently → no race conditions
- [ ] SMTP server down → graceful degradation

**Edge Cases**:
- [ ] Recipient email with special characters (user+tag@example.com)
- [ ] Subject with unicode characters (emoji, Chinese, Arabic)
- [ ] Template variables with HTML tags (should be escaped)
- [ ] Very long subject (> 500 chars) → truncated or rejected
- [ ] Very large template variables (> 1MB JSON) → handled
- [ ] User with no preferences record → defaults used
- [ ] Email log retry_count at max_retries → status set to 'failed'

**Verification**:
```bash
# Run integration tests
pytest backend/tests/integration/test_email_workflow.py -v -s

# Test with real SMTP provider
SMTP_HOST=smtp.postmarkapp.com pytest backend/tests/integration/test_email_smtp.py
```

**Output**: Edge case results + failure scenarios.

---

### Stage 7: Documentation & Deployment Readiness (30 minutes)

**Objective**: Ensure documentation complete and deployment ready.

**Documentation Checklist**:
- [ ] `docs/db_datamodel.md` updated with `email_logs` table
- [ ] `docs/api-design.md` updated with admin email endpoints
- [ ] Environment variable documentation complete
- [ ] Migration tested (upgrade/downgrade)
- [ ] README updated (if applicable)
- [ ] Inline code comments for complex logic

**Deployment Checklist**:
- [ ] Environment variables documented
- [ ] SMTP provider configured (Postmark/Mailgun/SendGrid)
- [ ] DNS records configured (SPF/DKIM/DMARC)
- [ ] Email templates tested in Gmail, Outlook, iOS Mail
- [ ] Migration dry-run successful
- [ ] Rollback plan tested

**Verification**:
```bash
# Check documentation
diff <(grep "email_logs" docs/db_datamodel.md) /dev/null
grep -A 10 "POST /api/v1/admin/emails" docs/api-design.md

# Test migration rollback
alembic downgrade -1
alembic upgrade head
```

**Output**: Documentation gaps + deployment blockers.

---

## Review Summary Template

After completing all 7 stages, provide a summary:

```markdown
# Code Review Summary: F043-Part1

**Reviewer**: [Your Name]
**Date**: [YYYY-MM-DD]
**Status**: [APPROVED / APPROVED WITH CHANGES / REJECTED]

## Executive Summary
[2-3 sentences summarizing overall code quality]

## Stage Results

| Stage | Status | Issues Found | Severity |
|-------|--------|--------------|----------|
| 1. Design Compliance | ✅ PASS | 0 | - |
| 2. Test Coverage | ✅ PASS | 0 | - |
| 3. Security Audit | ⚠️ PASS WITH ISSUES | 2 | MEDIUM |
| 4. Code Quality | ✅ PASS | 0 | - |
| 5. Performance | ✅ PASS | 0 | - |
| 6. Integration | ✅ PASS | 0 | - |
| 7. Documentation | ✅ PASS | 0 | - |

## Critical Issues (Must Fix)
[List any CRITICAL or HIGH severity issues that block merge]

## Non-Critical Issues (Should Fix)
[List MEDIUM severity issues]

## Suggestions (Nice to Have)
[List LOW severity issues or improvements]

## Approval Decision

**Status**: [APPROVED / APPROVED WITH CHANGES / REJECTED]

**Reasoning**: [Explain decision]

**Next Steps**:
1. [Action item 1]
2. [Action item 2]
```

---

## Review Tools

Use these tools during review:

```bash
# Full quality check
./scripts/quality-check.sh backend/app/services/email_service.py

# Test coverage
pytest --cov=backend/app/services --cov-report=html

# Security scan
bandit -r backend/app/services/email_service.py

# Type checking
mypy backend/app/services/ --strict

# Linting
ruff check backend/app/services/

# Complexity
radon cc backend/app/services/email_service.py -a
```

---

## Success Criteria

This review is SUCCESSFUL if:
- ✅ All 7 stages completed
- ✅ No CRITICAL issues
- ✅ ≤ 2 HIGH severity issues
- ✅ Test coverage ≥ 85%
- ✅ All tests passing
- ✅ Security scan clean (or issues documented)
- ✅ Performance requirements met
- ✅ Documentation complete

---

**Remember: Be thorough but constructive. The goal is to ship high-quality code, not to nitpick. Focus on issues that affect security, correctness, or maintainability.**
