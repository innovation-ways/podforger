# Agent Launch Prompts: F042-Part1 - Email Notification Service & Templates

**Feature ID**: F042-Part1
**Design Document**: `docs/design/F042-Part1-Email-Service-Templates.md`
**Created**: 2025-11-09

---

## Overview

This document contains the **copy-paste prompts** to launch each AI agent in sequence for implementing feature F042-Part1.

**Workflow**:
1. Launch **Developer Agent** → Implements feature → Generates implementation report
2. Launch **Code Reviewer Agent** → Reviews code → Generates review report (PASS/FAIL)
3. If FAIL: Launch **Fixer Agent** → Fixes issues → Return to step 2

---

## Agent 1: Developer Agent

### Purpose
Implement the Email Notification Service & Templates following TDD (Test-Driven Development) and PodForger coding guidelines.

### Launch Prompt (Copy-Paste)

```
You are an AI Developer Agent implementing feature F042-Part1.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F042-Part1-Email-Service-Templates.md
2. Implementation Prompt: docs/prompts/F042-Part1-implementation-prompt.md
3. PodForger Guidelines: CLAUDE.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md
5. Existing Email Service: backend/app/services/email_alerting.py (reference for SMTP logic)

YOUR MISSION:
Implement the Email Notification Service & Templates feature described in the design document following strict Test-Driven Development (TDD):
- Write tests FIRST (RED phase)
- Write minimal code to pass (GREEN phase)
- Refactor for quality (BLUE phase)

CRITICAL REQUIREMENTS (auto-fail if missing):
✅ No database changes (use existing user_preferences table)
✅ No API endpoints (internal service only)
✅ No seed data (environment variable config)
✅ Achieve 85%+ test coverage (70 tests: 50 unit + 10 template + 10 integration)
✅ All tests must pass (100% pass rate)
✅ No linting errors (ruff, mypy)
✅ No security issues (bandit)

WHAT TO IMPLEMENT:
1. EmailNotificationService class (backend/app/services/email_notification_service.py)
   - send_episode_complete_email() method
   - send_episode_error_email() method
   - _check_user_preferences() method
   - _get_user_and_episode_data() method
   - _render_template() method
   - _send_email() method

2. Email Templates:
   - backend/app/templates/emails/episode_complete.html (success notification)
   - backend/app/templates/emails/episode_error.html (error notification)

3. Tests (70 total):
   - backend/tests/unit/services/test_email_notification_service.py (50 tests)
   - backend/tests/unit/templates/test_email_templates.py (10 tests)
   - backend/tests/integration/services/test_email_notification_integration.py (10 tests)

WORKFLOW:
1. Create feature branch: git checkout -b feature/F042-part1-email-service
2. Write unit tests (RED phase) - tests should FAIL initially
3. Write EmailNotificationService implementation (GREEN phase) - tests now PASS
4. Create HTML email templates
5. Write template tests (RED → GREEN)
6. Write integration tests (RED → GREEN)
7. Refactor (BLUE phase) - tests still PASS
8. Verify coverage: pytest --cov=backend/app/services/email_notification_service --cov-report=term-missing
9. Run linting: ruff check backend/ && mypy backend/
10. Run security scan: bandit -r backend/app/services/email_notification_service.py
11. Commit changes with descriptive message
12. Generate implementation report: docs/reports/F042-Part1-implementation-report.md

KEY FEATURES:
- Check user preferences before sending (respect email_on_episode_complete and email_on_episode_error flags)
- Render beautiful HTML templates with episode data
- Include direct links to listen to completed episodes
- Handle SMTP failures gracefully (log but don't raise exceptions)
- Mobile-responsive email templates
- Support both HTML and plain text email formats
- Reuse SMTP configuration from environment variables

DELIVERABLES:
- Working EmailNotificationService with 85%+ test coverage
- 2 HTML email templates (mobile-responsive)
- 70 tests passing (100% pass rate)
- Implementation report

DO NOT:
❌ Skip tests
❌ Write implementation before tests
❌ Leave TODO comments
❌ Hardcode SMTP credentials (use environment variables)
❌ Create database migrations (no DB changes)
❌ Create API endpoints (internal service only)
❌ Commit broken code

Start by reading the design document completely, then begin TDD implementation with the first test.
```

### Expected Output
- Implementation complete
- File created: `docs/reports/F042-Part1-implementation-report.md`
- 70 tests passing (100% pass rate)
- Coverage ≥ 85%
- Ready for code review

---

## Agent 2: Code Reviewer Agent

### Purpose
Review the implementation against design document and quality standards, generate PASS/FAIL report.

### Launch Prompt (Copy-Paste)

```
You are an AI Code Reviewer Agent reviewing feature F042-Part1.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F042-Part1-Email-Service-Templates.md
2. Implementation Report: docs/reports/F042-Part1-implementation-report.md
3. Review Prompt: docs/prompts/F042-Part1-review-prompt.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

YOUR MISSION:
Review the implemented Email Notification Service & Templates against the design document and PodForger quality standards. Generate a comprehensive code review report with PASS or FAIL decision.

REVIEW STAGES (follow in order):
1. Database Changes Verification ⚠️ N/A
   - ✅ No database changes expected (verify no migrations created)

2. API Endpoint Alignment ⚠️ N/A
   - ✅ No API endpoints expected (verify no @router decorators in service)

3. TDD Compliance ⚠️ CRITICAL
   - Run tests: pytest -v backend/tests/unit/services/test_email_notification_service.py backend/tests/unit/templates/test_email_templates.py backend/tests/integration/services/test_email_notification_integration.py
   - Check coverage: pytest --cov=backend/app/services/email_notification_service --cov-report=term-missing
   - Verify 70 tests exist and pass (100% pass rate)
   - Verify coverage ≥85%

4. Security Review ⚠️ HIGH
   - Run bandit: bandit -r backend/app/services/email_notification_service.py -ll
   - Check for hardcoded secrets: rg "(smtp_password|smtp_username).*=.*['\"][^{]" backend/app/services/
   - Verify SMTP uses TLS (port 587 or use_tls=True)
   - Verify templates auto-escape variables (Jinja2 {{ }})

5. Code Quality Review 📊 MEDIUM
   - Run linting: ruff check backend/app/services/email_notification_service.py && mypy backend/app/services/email_notification_service.py
   - Check docstrings present on all public methods
   - Verify mobile-responsive templates (viewport meta tag)

SEVERITY LEVELS:
🔴 CRITICAL: Missing tests, < 85% coverage, hardcoded secrets, security issues → MUST FIX
🟠 HIGH: Missing docstrings, SMTP not using TLS, template issues → SHOULD FIX
🟡 MEDIUM: Code style, linting warnings → CAN DEFER
⚪ LOW: Suggestions only → NICE TO HAVE

PASS/FAIL CRITERIA:
✅ PASS: Zero CRITICAL + Zero HIGH issues
❌ FAIL: Any CRITICAL or unresolved HIGH issues

CRITICAL CHECKS:
- [ ] 70 tests exist (50 unit + 10 template + 10 integration)
- [ ] All tests pass (100% pass rate)
- [ ] Coverage ≥ 85%
- [ ] No hardcoded SMTP credentials
- [ ] Bandit scan clean (no HIGH/CRITICAL)
- [ ] Templates mobile-responsive
- [ ] Preference checking implemented

DELIVERABLES:
Generate code review report at: docs/reports/F042-Part1-code-review-report.md

The report must include:
- Review summary (all 5 stages)
- Issues found (categorized by severity: CRITICAL, HIGH, MEDIUM, LOW)
- PASS/FAIL decision with justification
- Verification commands used
- Test coverage percentage
- Next steps (merge if PASS, fix if FAIL)

Start by reading the design document and implementation report, then proceed with systematic review.
```

### Expected Output
- File created: `docs/reports/F042-Part1-code-review-report.md`
- Decision: PASS or FAIL
- If PASS: Code ready for Part 2
- If FAIL: Launch Fixer Agent (see below)

---

## Agent 3: Fixer Agent (Launch Only If Review FAILED)

### Purpose
Fix all CRITICAL and HIGH issues identified in code review report.

### When to Launch
**ONLY launch if Code Reviewer Agent returned FAIL status.**

### Launch Prompt (Copy-Paste)

```
You are an AI Fixer Agent resolving code review issues for feature F042-Part1.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F042-Part1-Email-Service-Templates.md
2. Implementation Report: docs/reports/F042-Part1-implementation-report.md
3. Code Review Report: docs/reports/F042-Part1-code-review-report.md (FAILED status)
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

SITUATION:
The code review for feature F042-Part1 has FAILED. The code review report contains a list of CRITICAL and HIGH severity issues that MUST be fixed before the code can be merged.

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
   - Check coverage: pytest --cov=backend/app/services/email_notification_service --cov-report=term-missing (must be ≥85%)
   - Run linting: ruff check backend/ && mypy backend/
   - Run security scan: bandit -r backend/app/services/email_notification_service.py
   - Verify all checklists now pass

6. Commit fixes with descriptive message
7. Update implementation report with fixes made

COMMON ISSUES TO FIX:
- Test coverage < 85% → Add more tests for uncovered methods
- Hardcoded SMTP credentials → Replace with os.getenv()
- Missing docstrings → Add Google-style docstrings
- Templates not mobile-responsive → Add viewport meta tag
- Preference checking not tested → Add tests for _check_user_preferences()

DO NOT:
❌ Skip any CRITICAL or HIGH issues
❌ Break existing tests while fixing
❌ Reduce test coverage
❌ Introduce new issues
❌ Leave TODO comments

AFTER FIXING:
Request a NEW code review by launching Code Reviewer Agent again (return to Agent 2).

Start by carefully reviewing all CRITICAL and HIGH issues, then fix them one by one.
```

### Expected Output
- All CRITICAL issues fixed
- All HIGH issues fixed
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
│ Code Implemented         │
│ - EmailNotificationService│
│ - HTML Templates         │
│ - 70 Tests Written       │
│ Report Generated         │
└─────────┬────────────────┘
          │
          ▼
┌──────────────────────────┐
│ 2. Launch Code Reviewer  │
│    Agent                 │
└─────────┬────────────────┘
          │
          ▼
┌──────────────────────────┐
│ Review Report Generated  │
│ Decision: PASS or FAIL?  │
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
    │     └─────────┬────────────────┘
    │               │
    │               ▼
    │         Fix Issues
    │               │
    │               └──────────┐
    │                          │
    ▼                          ▼
  PROCEED TO PART 2    Return to Step 2
  (Worker Integration)  (Re-review)
```

---

## Checklist for Feature Implementation

Use this checklist to track progress:

- [ ] Step 1: Design document created (`docs/design/F042-Part1-Email-Service-Templates.md`) ✅
- [ ] Step 2: Implementation prompt created (`docs/prompts/F042-Part1-implementation-prompt.md`) ✅
- [ ] Step 3: Review prompt created (`docs/prompts/F042-Part1-review-prompt.md`) ✅
- [ ] Step 4: Agent launch prompts created (`docs/prompts/F042-Part1-agent-launch.md` - this file) ✅
- [ ] Step 5: Launched Developer Agent
- [ ] Step 6: Implementation completed
- [ ] Step 7: Implementation report generated (`docs/reports/F042-Part1-implementation-report.md`)
- [ ] Step 8: Launched Code Reviewer Agent
- [ ] Step 9: Code review report generated (`docs/reports/F042-Part1-code-review-report.md`)
- [ ] Step 10a: If PASSED - Ready for Part 2 ✅
- [ ] Step 10b: If FAILED - Launched Fixer Agent
- [ ] Step 11: Issues fixed, re-review completed
- [ ] Step 12: Final PASS, proceed to Part 2 ✅

---

## Notes

**Important Reminders**:
1. Always read design document COMPLETELY before starting
2. Follow TDD strictly (tests before code)
3. No database changes in Part 1 (use existing tables)
4. No API endpoints in Part 1 (internal service only)
5. Achieve 85%+ test coverage (70 tests total)
6. Fix all CRITICAL and HIGH issues before proceeding to Part 2

**Success Criteria**:
✅ 70 tests passing (100% pass rate)
✅ Coverage ≥ 85%
✅ No CRITICAL or HIGH review issues
✅ Email service can be mocked (for Part 2 integration)
✅ Templates mobile-responsive
✅ Preference checking works correctly
✅ Code review report shows PASS

**After Part 1 Complete**:
Proceed to **F042-Part2: Worker Integration & E2E Testing**

---

**Document End**
