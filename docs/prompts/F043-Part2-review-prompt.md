# Code Review Prompt: F043-Part2 - Weekly Newsletter Generation & Delivery

**Feature**: F043-Part2 - Weekly Newsletter Generation & Delivery
**Design Document**: `docs/design/F043-Part2-Newsletter-Generation.md`
**Implementation Prompt**: `docs/prompts/F043-Part2-implementation-prompt.md`
**Reviewer Agent**: Code Review Expert
**Review Type**: Comprehensive 7-Stage Review

---

## Your Mission

You are conducting a comprehensive code review of the Weekly Newsletter system (F043-Part2). Your review must be systematic, thorough, and identify issues before they reach production.

Follow the **7-stage review process** exactly as documented in `docs/AI_DEVELOPMENT_GUIDELINE.md`.

---

## Review Stages

### Stage 1: Design Compliance Review (30 minutes)

**Checklist**:
- [ ] NewsletterService implements all required methods
  - [ ] `get_new_episodes_for_user()` - fetches episodes from last 7 days
  - [ ] `group_episodes_by_podcast()` - groups by podcast
  - [ ] `generate_newsletter()` - renders HTML/plaintext
  - [ ] `is_user_eligible()` - checks preferences
  - [ ] `send_newsletter()` - sends email via EmailService
- [ ] Newsletter template created
  - [ ] `weekly_digest.html` and `weekly_digest.txt`
  - [ ] Includes podcast cover images
  - [ ] Includes episode metadata (duration, publish date)
  - [ ] Includes unsubscribe link
  - [ ] Mobile-responsive design
- [ ] Scheduled task integrated
  - [ ] Task registered in `scheduled_tasks` table
  - [ ] Cron expression: every Monday 9:00 AM
  - [ ] Task calls `send_newsletter()` for all eligible users
- [ ] Admin API endpoints implemented
  - [ ] POST `/api/v1/admin/newsletters/send-weekly-digest`
  - [ ] GET `/api/v1/admin/newsletters/preview`
  - [ ] Admin-only authentication

**Verification**:
```bash
cat backend/app/services/newsletter_service.py
cat backend/app/templates/emails/weekly_digest/weekly_digest.html
grep -n "send_weekly_newsletters" backend/app/core/scheduler.py
```

---

### Stage 2: Test Coverage & TDD Verification (45 minutes)

**Checklist**:
- [ ] Test coverage ≥ 85% for newsletter_service.py
- [ ] Tests written BEFORE implementation
- [ ] All test categories implemented:
  - [ ] Newsletter content generation (8+ tests)
  - [ ] User eligibility (4+ tests)
  - [ ] Episode filtering (4+ tests)
  - [ ] Scheduled task integration (4+ tests)
  - [ ] Email delivery (4+ tests)
  - [ ] Error handling (4+ tests)
  - [ ] Edge cases (4+ tests)
- [ ] Integration tests (15+ tests)
- [ ] Template tests (10+ tests)

**Verification**:
```bash
pytest --cov=backend/app/services/newsletter_service --cov-report=term-missing --cov-report=html
pytest backend/tests/unit/services/test_newsletter_service.py -v
pytest backend/tests/integration/test_newsletter_workflow.py -v
```

---

### Stage 3: Security Audit (60 minutes)

**Security Checklist**:

**3.1 User Privacy**:
- [ ] Newsletter shows only user's own subscribed podcasts
- [ ] No cross-user data leakage
- [ ] User preferences respected (`email_weekly_digest`)
- [ ] BCC all recipients (don't expose email addresses)

**3.2 Email Security**:
- [ ] Unsubscribe link in every newsletter (CAN-SPAM)
- [ ] Unsubscribe token is cryptographically secure
- [ ] Newsletter doesn't include sensitive user data
- [ ] Email rate limiting implemented (prevent spam)

**3.3 Query Security**:
- [ ] No SQL injection vulnerabilities (use SQLAlchemy ORM)
- [ ] Episode query filters by user_id (no data leakage)
- [ ] Query has LIMIT clause (prevent memory overflow)

**3.4 CAN-SPAM Compliance**:
- [ ] Every newsletter has unsubscribe link
- [ ] Company physical address in footer
- [ ] Accurate From/Subject lines
- [ ] Clear identification as PodForger newsletter

**Verification**:
```bash
bandit -r backend/app/services/newsletter_service.py
grep -n "unsubscribe" backend/app/templates/emails/weekly_digest/weekly_digest.html
```

---

### Stage 4: Code Quality & Best Practices (45 minutes)

**Checklist**:

**4.1 Code Style**:
- [ ] PEP 8 compliant (ruff clean)
- [ ] Type hints on all public methods
- [ ] Docstrings on all public methods
- [ ] No commented-out code
- [ ] No TODO comments

**4.2 Error Handling**:
- [ ] Database errors caught and logged
- [ ] Email service errors handled
- [ ] Template rendering errors handled
- [ ] Missing data handled gracefully (e.g., no cover image)

**4.3 Logging**:
- [ ] Appropriate log levels (DEBUG, INFO, WARNING, ERROR)
- [ ] No sensitive data in logs (user emails, tokens)
- [ ] Logs include user_id for tracing

**4.4 Performance**:
- [ ] Database query optimized (joinedload for podcast)
- [ ] Query has LIMIT clause (max 100 episodes)
- [ ] Template caching implemented
- [ ] Async/await used correctly

**Verification**:
```bash
ruff check backend/app/services/newsletter_service.py
mypy backend/app/services/newsletter_service.py --strict
radon cc backend/app/services/newsletter_service.py -a
```

---

### Stage 5: Performance & Scalability Review (30 minutes)

**Performance Checklist**:
- [ ] Newsletter generation < 5 seconds per user (P95)
- [ ] Database query < 500ms per user (P95)
- [ ] Can handle 100+ newsletters per minute
- [ ] Batch processing implemented (prevent database overload)

**Load Testing**:
```python
# Test newsletter generation for 1000 users
import asyncio
import time

async def test_1000_users():
    start = time.time()
    tasks = [newsletter_service.send_newsletter(user_id) for user_id in range(1, 1001)]
    await asyncio.gather(*tasks)
    duration = time.time() - start
    print(f"Sent 1000 newsletters in {duration:.2f}s ({1000/duration:.1f} newsletters/sec)")

asyncio.run(test_1000_users())
```

**Profiling**:
```bash
python -m cProfile -o newsletter_service.prof backend/app/services/newsletter_service.py
```

---

### Stage 6: Integration & Edge Case Testing (45 minutes)

**Integration Tests**:
- [ ] Full newsletter workflow (fetch episodes → generate → send)
- [ ] Scheduled task triggers newsletter generation
- [ ] Newsletter sent to eligible users only
- [ ] User preferences respected (skip if disabled)
- [ ] Failed deliveries retried

**Edge Cases**:
- [ ] User with 0 new episodes → no newsletter sent
- [ ] User with 100+ episodes → capped at 100
- [ ] Episode with missing cover image → handled gracefully
- [ ] Episode title with unicode (emoji, Chinese) → rendered correctly
- [ ] User with `email_weekly_digest=False` → skipped
- [ ] Podcast with no cover image → uses placeholder

**Verification**:
```bash
pytest backend/tests/integration/test_newsletter_workflow.py -v -s
```

---

### Stage 7: Documentation & Deployment Readiness (30 minutes)

**Documentation Checklist**:
- [ ] `docs/api-design.md` updated (admin newsletter endpoints)
- [ ] Environment variable documentation complete
- [ ] Scheduled task documented
- [ ] Inline code comments for complex logic

**Deployment Checklist**:
- [ ] Environment variables configured
- [ ] Scheduled task tested (manually trigger)
- [ ] Newsletter tested in Gmail, Outlook, iOS Mail
- [ ] Newsletter mobile-responsive (test on real device)
- [ ] Monitoring in place (email delivery metrics)

**Verification**:
```bash
grep -A 10 "POST /api/v1/admin/newsletters" docs/api-design.md
grep "NEWSLETTER_ENABLED" .env.example
```

---

## Review Summary Template

```markdown
# Code Review Summary: F043-Part2

**Reviewer**: [Your Name]
**Date**: [YYYY-MM-DD]
**Status**: [APPROVED / APPROVED WITH CHANGES / REJECTED]

## Executive Summary
[2-3 sentences]

## Stage Results

| Stage | Status | Issues | Severity |
|-------|--------|--------|----------|
| 1. Design Compliance | ✅ PASS | 0 | - |
| 2. Test Coverage | ✅ PASS | 0 | - |
| 3. Security Audit | ⚠️ ISSUES | 1 | MEDIUM |
| 4. Code Quality | ✅ PASS | 0 | - |
| 5. Performance | ✅ PASS | 0 | - |
| 6. Integration | ✅ PASS | 0 | - |
| 7. Documentation | ✅ PASS | 0 | - |

## Critical Issues
[List any blocking issues]

## Non-Critical Issues
[List should-fix issues]

## Approval Decision
**Status**: [APPROVED / APPROVED WITH CHANGES / REJECTED]
**Next Steps**: [Actions required]
```

---

## Success Criteria

This review is SUCCESSFUL if:
- ✅ All 7 stages completed
- ✅ No CRITICAL issues
- ✅ Test coverage ≥ 85%
- ✅ Performance requirements met
- ✅ Newsletter renders in 3 email clients
- ✅ CAN-SPAM compliant

---

**Remember: Focus on security, correctness, and user experience. The newsletter represents PodForger to users weekly.**
