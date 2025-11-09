# Agent Launch Prompts: F047-Part2 - Services & Business Logic

## Developer Agent

```
Implement F047-Part2: Stripe Integration - Services & Business Logic.

**Mission**: Implement 6 core service classes with complete Stripe API integration.

**Design Doc**: `docs/design/F047-Part2-Services-Business-Logic.md` (1567 lines - READ ALL)
**Implementation Guide**: `docs/prompts/F047-Part2-implementation-prompt.md`

**CRITICAL Requirements**:
- TDD MANDATORY (tests first, then implementation)
- 85%+ coverage required
- Part 1 MUST be complete (verify migration ran)
- Use Stripe test mode API keys
- NO stubs, NO TODOs, NO placeholders

**Deliverables**:
- [ ] 6 service classes (customer, payment_method, subscription, invoice, usage_tracking, webhook_handler)
- [ ] Custom exceptions (7 classes)
- [ ] Stripe error translation utility
- [ ] 213+ unit tests (all passing)
- [ ] 15+ integration tests (all passing, Stripe Test Mode)
- [ ] 85%+ test coverage
- [ ] Implementation report

**Implementation Order** (respect dependencies):
1. CustomerService → 2. PaymentMethodService → 3. SubscriptionService →
4. InvoiceService (parallel) & UsageTrackingService → 5. WebhookHandlerService

**Start**: Read design doc, verify Part 1 complete, set Stripe test API keys in .env
```

---

## Code Reviewer Agent

```
Review F047-Part2: Stripe Integration - Services & Business Logic.

**Mission**: Conduct 5-stage systematic review. PASS requires ZERO CRITICAL/HIGH issues.

**Review Guide**: `docs/prompts/F047-Part2-review-prompt.md`
**Design Doc**: `docs/design/F047-Part2-Services-Business-Logic.md`
**Implementation Report**: `docs/reports/F047-Part2-implementation-report.md`

**5-Stage Review**:
1. ⚠️ CRITICAL: Service Implementation (all 6 services complete)
2. ⚠️ CRITICAL: TDD Compliance (85%+ coverage, all tests pass)
3. ⚠️ HIGH: Stripe Integration (correct API usage, error handling)
4. ⚠️ CRITICAL: Security (webhook signatures, user isolation, no card data)
5. ⚠️ MEDIUM: Code Quality (linting, docs, logging)

**Pass Criteria**: ZERO CRITICAL + ZERO HIGH issues

**Critical Checks**:
- [ ] 213+ unit tests passing
- [ ] 15+ integration tests passing
- [ ] Coverage >= 85%
- [ ] Webhook signature verification implemented
- [ ] NO hardcoded Stripe keys
- [ ] User isolation enforced
- [ ] Quota enforcement working

**Deliverable**: `docs/reports/F047-Part2-code-review-report.md` with PASS/FAIL decision

**Start**: Run full test suite, verify coverage, then proceed through 5 stages.
```

---

## Bug Fixer Agent

```
Fix bugs found in F047-Part2 code review.

**Code Review Report**: `docs/reports/F047-Part2-code-review-report.md`
**Design Doc**: `docs/design/F047-Part2-Services-Business-Logic.md`

**Fix Priority**:
1. CRITICAL 🔴 (Fix ALL):
   - Test failures
   - Coverage < 85%
   - Security vulnerabilities
   - Missing webhook signature verification
   - User isolation broken

2. HIGH 🟠 (Fix ALL):
   - Incorrect Stripe API usage
   - Missing error handling
   - Non-idempotent operations

**After Fixes**:
- Run tests: `pytest tests/ -v`
- Check coverage: `pytest --cov=app.services --cov-report=term-missing`
- Run linting: `ruff check backend/`
- Create fix report: `docs/reports/F047-Part2-bug-fix-report.md`

**Start**: Read review report, prioritize by severity, fix CRITICAL first.
```
