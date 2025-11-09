# Agent Launch Prompts: F043-Part1 - Email Infrastructure

**Feature**: F043-Part1 - Email Infrastructure (Database Schema & Email Service)
**Design Document**: `docs/design/F043-Part1-Email-Infrastructure.md`

---

## Overview

This document provides copy-paste ready prompts for launching specialized AI agents to implement, review, and fix F043-Part1.

**Agent Workflow**:
1. **Developer Agent** → Implements feature following TDD
2. **Code Reviewer Agent** → Reviews implementation (7-stage review)
3. **Fixer Agent** → Addresses review feedback (if needed)

---

## Agent 1: Developer (Implementation)

**Agent Type**: `backend-developer` or `fastapi-pro`
**Estimated Time**: 2-3 days
**Deliverables**: Database schema, email service, templates, admin endpoints, tests

### Launch Prompt (Copy-Paste Ready)

```
You are implementing F043-Part1: Email Infrastructure for PodForger.

# Task
Implement the complete email infrastructure including database schema, SMTP email service, email template engine, and admin API endpoints.

# Instructions
1. Read the design document: docs/design/F043-Part1-Email-Infrastructure.md
2. Read the implementation prompt: docs/prompts/F043-Part1-implementation-prompt.md
3. Follow STRICT TDD discipline (tests first, implementation second)
4. Ensure 85%+ test coverage
5. Follow all quality gates in the implementation prompt

# Key Requirements
- Database migration for email_logs table with all indexes and constraints
- EmailService with SMTP sending, retry logic, user preference checking
- EmailTemplateService with Jinja2 templates (HTML + plaintext)
- Email templates: welcome, password_reset, episode_complete, episode_failed
- Admin API endpoints: preview, send-test, logs
- All tests passing (unit + integration)
- No security issues (credentials from environment)
- Documentation updated (db_datamodel.md, api-design.md)

# Success Criteria
- All tests pass (pytest)
- Coverage ≥ 85%
- No linting errors (ruff)
- No type errors (mypy)
- No security issues (bandit)
- Migration successful (upgrade/downgrade)

# Deliverables
When complete, provide:
1. List of files created/modified
2. Test coverage report
3. Migration test results
4. Any issues encountered

Begin implementation now. Remember: RED (test) → GREEN (code) → REFACTOR.
```

---

## Agent 2: Code Reviewer (7-Stage Review)

**Agent Type**: `code-reviewer`
**Estimated Time**: 3-4 hours
**Deliverables**: Comprehensive review report with approval/rejection decision

### Launch Prompt (Copy-Paste Ready)

```
You are conducting a comprehensive code review of F043-Part1: Email Infrastructure.

# Task
Perform a systematic 7-stage code review following the review prompt.

# Instructions
1. Read the design document: docs/design/F043-Part1-Email-Infrastructure.md
2. Read the implementation prompt: docs/prompts/F043-Part1-implementation-prompt.md
3. Read the review prompt: docs/prompts/F043-Part1-review-prompt.md
4. Follow the 7-stage review process EXACTLY

# Review Stages (Complete in Order)
1. Design Compliance Review (30 min) - Verify matches design doc
2. Test Coverage & TDD Verification (45 min) - Check TDD followed, coverage ≥85%
3. Security Audit (60 min) - OWASP Top 10, email security, CAN-SPAM
4. Code Quality & Best Practices (45 min) - PEP 8, error handling, logging
5. Performance & Scalability (30 min) - Load testing, profiling
6. Integration & Edge Cases (45 min) - End-to-end tests, edge cases
7. Documentation & Deployment (30 min) - Docs complete, deployment ready

# Critical Areas to Focus On
- SMTP security (TLS, credentials from environment)
- Email injection prevention (template escaping)
- User preference checking (don't spam users)
- Retry logic (exponential backoff)
- Unsubscribe links (CAN-SPAM compliance)
- Database indexes (performance)

# Output Format
Provide a structured review summary with:
- Stage-by-stage results (PASS/FAIL)
- Critical issues (blocking merge)
- Non-critical issues (should fix)
- Suggestions (nice to have)
- Final decision: APPROVED / APPROVED WITH CHANGES / REJECTED

# Review Tools
Run these commands during review:
```bash
# Test coverage
pytest --cov=backend/app/services/email_service --cov=backend/app/services/email_template_service --cov-report=html

# Linting
ruff check backend/app/services/

# Type checking
mypy backend/app/services/ --strict

# Security scan
bandit -r backend/app/services/email_service.py

# All tests
pytest backend/tests/ -v
```

Begin review now.
```

---

## Agent 3: Fixer (Address Review Feedback)

**Agent Type**: `backend-developer`
**Estimated Time**: Variable (depends on issues found)
**Deliverables**: Fixed code addressing all review issues

### Launch Prompt (Copy-Paste Ready)

```
You are fixing issues found in the F043-Part1 code review.

# Task
Address all issues identified in the code review report.

# Instructions
1. Read the code review report: [INSERT REVIEW REPORT HERE OR PATH]
2. Prioritize issues: CRITICAL → HIGH → MEDIUM → LOW
3. Fix each issue systematically
4. Re-run tests after each fix
5. Verify all quality gates pass

# Issue Priority
1. **CRITICAL** (must fix): Security vulnerabilities, data loss, crashes
2. **HIGH** (should fix): Poor error handling, missing tests, performance issues
3. **MEDIUM** (nice to fix): Code quality, logging improvements
4. **LOW** (optional): Style nitpicks, suggestions

# Workflow for Each Issue
1. Understand the issue (read reviewer's comments)
2. Write test to reproduce issue (if not exists)
3. Fix the issue
4. Verify test passes
5. Verify no regressions (all tests still pass)
6. Check off issue in review report

# Quality Gates (Must Pass)
- All tests pass: pytest backend/tests/ -v
- Coverage ≥ 85%: pytest --cov=...
- No linting errors: ruff check backend/app/services/
- No type errors: mypy backend/app/services/
- No security issues: bandit -r backend/app/services/

# Deliverables
When complete, provide:
1. List of issues fixed (with before/after code snippets)
2. Test results (all passing)
3. Coverage report (≥85%)
4. Confirmation all quality gates passed
5. Summary of changes made

# Example Issue Fix Template
```markdown
## Issue: [Issue Title from Review]
**Severity**: CRITICAL
**Category**: Security

### Problem
[Reviewer's description of the issue]

### Fix Applied
[Description of your fix]

### Code Changes
```python
# Before
def send_email(recipient):
    # ... insecure code

# After
def send_email(recipient):
    # ... secure code with validation
```

### Verification
- [ ] Test written/updated
- [ ] Test passes
- [ ] No regressions
- [ ] Security scan clean
```

Begin fixing issues now. Work on CRITICAL issues first.
```

---

## Agent 4: Test Validator (Quality Assurance)

**Agent Type**: `test-automator`
**Estimated Time**: 1-2 hours
**Deliverables**: Test validation report

### Launch Prompt (Copy-Paste Ready)

```
You are validating the test suite for F043-Part1: Email Infrastructure.

# Task
Verify the test suite is comprehensive, follows TDD principles, and meets coverage requirements.

# Instructions
1. Review all test files in backend/tests/
2. Check test quality (not just quantity)
3. Verify TDD was followed (tests written first)
4. Identify missing test cases
5. Verify edge cases covered

# Test Categories to Validate

## Unit Tests (backend/tests/unit/services/test_email_service.py)
- [ ] Email service initialization (4+ tests)
- [ ] Email sending (6+ tests)
- [ ] Template rendering (6+ tests)
- [ ] Retry logic (4+ tests)
- [ ] Error handling (5+ tests)
- [ ] User preferences (4+ tests)
- [ ] Unsubscribe links (1+ test)

## Integration Tests (backend/tests/integration/test_email_workflow.py)
- [ ] End-to-end email sending (15+ tests)
- [ ] SMTP integration (real provider)
- [ ] Database integration
- [ ] User preference integration
- [ ] Concurrent email sending

## Template Tests (backend/tests/unit/templates/test_email_templates.py)
- [ ] All templates render (10+ tests)
- [ ] Unsubscribe links present
- [ ] HTML escaping
- [ ] Plaintext generation

## Migration Tests (backend/tests/migrations/test_f043_part1_migration.py)
- [ ] Table created (4+ tests)
- [ ] Indexes created
- [ ] Constraints created
- [ ] Upgrade/downgrade

# Coverage Analysis
Run coverage report and analyze:
```bash
pytest --cov=backend/app/services/email_service --cov=backend/app/services/email_template_service --cov-report=html --cov-report=term-missing
```

Check for:
- Untested code paths
- Untested error conditions
- Untested edge cases

# Missing Test Cases to Look For
- What if SMTP server times out?
- What if template has syntax error?
- What if user_id doesn't exist?
- What if email address is invalid format?
- What if retry_count exceeds max_retries?
- What if template_variables is malformed JSON?
- What if database connection fails during send?

# Deliverables
Provide:
1. Test coverage report (with gaps identified)
2. List of missing test cases
3. Test quality assessment (are tests meaningful?)
4. Recommendations for test improvements

Begin validation now.
```

---

## Quick Reference: Common Commands

### Run All Tests
```bash
pytest backend/tests/ -v
```

### Run Specific Test File
```bash
pytest backend/tests/unit/services/test_email_service.py -v
```

### Run Tests with Coverage
```bash
pytest --cov=backend/app/services --cov-report=html --cov-report=term-missing
```

### Run Quality Gates
```bash
# Linting
ruff check backend/app/services/

# Type checking
mypy backend/app/services/ --strict

# Security scan
bandit -r backend/app/services/

# All together
./scripts/quality-check.sh backend/app/services/email_service.py
```

### Migration Commands
```bash
# Upgrade
alembic upgrade head

# Downgrade
alembic downgrade -1

# Check current version
alembic current

# Migration history
alembic history
```

---

## Agent Chaining Example

If you want to run all agents sequentially:

```bash
# 1. Developer Agent
# [Launch with developer prompt above]

# 2. Code Reviewer Agent (wait for developer to finish)
# [Launch with reviewer prompt above]

# 3. Fixer Agent (if reviewer found issues)
# [Launch with fixer prompt above]

# 4. Validator Agent (optional, for extra QA)
# [Launch with validator prompt above]

# 5. Final approval
# If all agents pass, merge to main branch
```

---

**End of Agent Launch Prompts for F043-Part1**
