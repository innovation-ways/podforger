# Agent Launch Prompts: F043-Part2 - Weekly Newsletter Generation & Delivery

**Feature**: F043-Part2 - Weekly Newsletter Generation & Delivery
**Design Document**: `docs/design/F043-Part2-Newsletter-Generation.md`

---

## Agent 1: Developer (Implementation)

**Agent Type**: `backend-developer` or `fastapi-pro`
**Estimated Time**: 2-3 days

### Launch Prompt (Copy-Paste Ready)

```
You are implementing F043-Part2: Weekly Newsletter Generation & Delivery for PodForger.

# Task
Implement automatic weekly newsletter generation and delivery, including newsletter service, email templates, scheduled task integration, and admin endpoints.

# Prerequisites
- F043-Part1 MUST be complete (email infrastructure exists)
- Verify email service can send emails
- Verify `email_logs` table exists

# Instructions
1. Read design doc: docs/design/F043-Part2-Newsletter-Generation.md
2. Read implementation prompt: docs/prompts/F043-Part2-implementation-prompt.md
3. Follow STRICT TDD discipline (tests first)
4. Ensure 85%+ test coverage

# Key Requirements
- NewsletterService with episode fetching, grouping, eligibility checking
- Newsletter email template (HTML + plaintext)
- Scheduled task (every Monday 9 AM)
- Admin API endpoints (manual trigger, preview)
- Performance: < 5s per user, 100 newsletters/min
- Newsletter renders in Gmail, Outlook, iOS Mail

# Success Criteria
- All tests pass
- Coverage ≥ 85%
- Newsletter template tested in 3 email clients
- Performance requirements met
- No security issues

# Deliverables
1. Files created/modified
2. Test coverage report
3. Performance test results
4. Newsletter screenshots (Gmail, Outlook, iOS)

Begin implementation. Remember: RED → GREEN → REFACTOR.
```

---

## Agent 2: Code Reviewer (7-Stage Review)

**Agent Type**: `code-reviewer`
**Estimated Time**: 3-4 hours

### Launch Prompt (Copy-Paste Ready)

```
You are reviewing F043-Part2: Weekly Newsletter Generation & Delivery.

# Task
Perform systematic 7-stage code review.

# Instructions
1. Read design doc: docs/design/F043-Part2-Newsletter-Generation.md
2. Read review prompt: docs/prompts/F043-Part2-review-prompt.md
3. Follow 7-stage process EXACTLY

# Critical Focus Areas
- User privacy (only show user's own podcasts)
- CAN-SPAM compliance (unsubscribe link)
- Performance (< 5s per user)
- Email template rendering (Gmail, Outlook, iOS)
- Scheduled task reliability
- Database query optimization

# Review Tools
```bash
# Coverage
pytest --cov=backend/app/services/newsletter_service --cov-report=html

# Tests
pytest backend/tests/ -v

# Security
bandit -r backend/app/services/newsletter_service.py

# Linting
ruff check backend/app/services/

# Type checking
mypy backend/app/services/ --strict
```

# Output
Structured review with:
- Stage results
- Critical issues (blocking)
- Non-critical issues
- Final decision: APPROVED/CHANGES NEEDED/REJECTED

Begin review now.
```

---

## Agent 3: Fixer (Address Review Feedback)

**Agent Type**: `backend-developer`
**Estimated Time**: Variable

### Launch Prompt (Copy-Paste Ready)

```
You are fixing issues from F043-Part2 code review.

# Task
Address all review issues systematically.

# Instructions
1. Read code review report
2. Prioritize: CRITICAL → HIGH → MEDIUM → LOW
3. Fix each issue with tests
4. Re-run quality gates

# Quality Gates
- All tests pass
- Coverage ≥ 85%
- No linting errors
- No type errors
- No security issues
- Performance < 5s per user

# Deliverables
1. Issues fixed (with code snippets)
2. Test results
3. Coverage report
4. Quality gates confirmation

Begin fixing. CRITICAL issues first.
```

---

## Agent 4: Newsletter Template Designer (Visual Validation)

**Agent Type**: `ui-visual-validator`
**Estimated Time**: 2-3 hours

### Launch Prompt (Copy-Paste Ready)

```
You are validating the newsletter template for F043-Part2.

# Task
Test newsletter template rendering across email clients and devices.

# Testing Matrix

## Email Clients (Desktop)
- [ ] Gmail (Chrome)
- [ ] Outlook Web (Edge)
- [ ] Outlook Desktop (Windows)

## Email Clients (Mobile)
- [ ] Gmail (iOS)
- [ ] iOS Mail (iPhone)
- [ ] Gmail (Android)

## Test Scenarios
1. Newsletter with 1 podcast, 1 episode
2. Newsletter with 5 podcasts, 20 episodes
3. Newsletter with missing podcast cover
4. Newsletter with unicode episode titles
5. Newsletter on mobile (portrait/landscape)

# Validation Checklist
- [ ] Podcast covers load correctly
- [ ] Episode metadata readable (duration, date)
- [ ] "Listen Now" buttons work
- [ ] Unsubscribe link present and visible
- [ ] Mobile-responsive (no horizontal scroll)
- [ ] Fonts readable (≥ 14px on mobile)
- [ ] No layout breaks
- [ ] Images have alt text
- [ ] Colors accessible (WCAG AA contrast)

# Deliverables
1. Screenshots from each email client
2. List of rendering issues
3. Recommendations for fixes

Begin testing.
```

---

## Quick Commands

### Run All Tests
```bash
pytest backend/tests/ -v
```

### Run Newsletter Service Tests
```bash
pytest backend/tests/unit/services/test_newsletter_service.py -v
```

### Test Coverage
```bash
pytest --cov=backend/app/services/newsletter_service --cov-report=html
```

### Performance Test
```bash
pytest backend/tests/performance/test_newsletter_performance.py -v
```

### Manually Trigger Newsletter (Admin)
```bash
curl -X POST http://localhost:8000/api/v1/admin/newsletters/send-weekly-digest \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"user_id": 1, "dry_run": false}'
```

### Preview Newsletter (Admin)
```bash
curl -X GET "http://localhost:8000/api/v1/admin/newsletters/preview?user_id=1" \
  -H "Authorization: Bearer $ADMIN_TOKEN"
```

---

**End of Agent Launch Prompts for F043-Part2**
