# F098 Test Review and Verification Prompt

**Agent Type**: code-reviewer or quality-engineer
**Priority**: REQUIRED
**Estimated Duration**: 2-3 hours
**Phase**: 4 of 4 (FINAL)

---

## Context

You are the final quality gate for PodForger's test enhancement initiative (F098). Previous agents have implemented tests for billing, authentication, and coverage improvement. Your role is to verify completeness, quality, and ensure no gaps remain before declaring production readiness.

**Reference Document**: `docs/design/DD-F098-Tests-Enhancement.md`

---

## Your Mission

Review all test implementations from Phases 1-3, verify they meet quality standards, identify any remaining gaps, and produce a final readiness report.

---

## Review Scope

### Files to Review (New/Modified Tests)

**Phase 1 - Billing Tests:**
```
tests/integration/webhooks/test_refund_webhooks.py
tests/integration/webhooks/test_dispute_webhooks.py
tests/integration/api/test_billing_cancel.py
tests/integration/billing/test_amount_edge_cases.py
tests/integration/billing/test_concurrent_operations.py
tests/unit/services/test_stripe_service.py (enhancements)
```

**Phase 2 - Auth Tests:**
```
tests/integration/auth/test_email_verification.py
tests/unit/auth/test_rate_limiting.py
tests/unit/core/test_nextauth.py (enhancements)
tests/unit/auth/test_password_validation.py (enhancements)
tests/integration/auth/test_concurrent_auth.py
```

**Phase 3 - Coverage Tests:**
```
tests/unit/services/test_task_scheduler.py
tests/unit/services/test_usage_history_service.py
tests/unit/tasks/test_classification_tasks.py
tests/unit/tasks/test_episode_tasks.py
tests/unit/core/test_episode_metrics.py
tests/unit/models/test_billing_models.py
```

---

## Review Checklist

### 1. Completeness Verification

For each deliverable in DD-F098, verify implementation:

**Billing (Phase 1):**
- [ ] Refund webhook: `charge.refunded` handler exists and tested
- [ ] Dispute webhook: `charge.dispute.created` handler exists and tested
- [ ] Cancel subscription: API endpoint fully tested
- [ ] Amount edge cases: 0, negative, MAX_INT, precision tested
- [ ] Stripe errors: timeout, 429, 401, 500 scenarios tested
- [ ] Concurrent operations: webhook and checkout concurrency tested

**Auth (Phase 2):**
- [ ] `resend_verification_email`: All scenarios tested
- [ ] `verify_email`: Token validation, expiry, reuse tested
- [ ] Rate limiting: `forgot_password` and `login` tested
- [ ] Cookie fallback: All three cookie names tested
- [ ] Password compatibility: bcrypt, unicode tested

**Coverage (Phase 3):**
- [ ] `task_scheduler.py` coverage ≥ 80%
- [ ] `usage_history_service.py` coverage ≥ 80%
- [ ] `classification_tasks.py` coverage ≥ 80%
- [ ] `episode_tasks.py` coverage ≥ 80%
- [ ] Core module tests exist

### 2. Quality Verification

For each test file, verify:

**Assertion Quality:**
```python
# REJECT - No meaningful assertion
def test_something():
    result = service.process()
    assert result is not None  # Too weak

# ACCEPT - Verifies behavior
def test_something():
    result = service.process()
    assert result.status == "success"
    assert result.count == expected_count
```

**Test Independence:**
- [ ] Tests don't depend on execution order
- [ ] Each test sets up its own data
- [ ] No shared mutable state between tests

**Edge Case Coverage:**
- [ ] Boundary values tested (0, max, empty)
- [ ] Error paths tested with specific assertions
- [ ] Null/None handling verified

**Mock Appropriateness:**
- [ ] External services mocked (Stripe, email)
- [ ] Database NOT mocked in integration tests
- [ ] Mocks verify call arguments, not just that calls happened

### 3. Security Review (Auth Tests)

- [ ] No hardcoded secrets in test code
- [ ] Rate limit tests don't use real delays
- [ ] Token tests verify cryptographic properties
- [ ] Password tests don't log actual passwords

### 4. Money Handling Review (Billing Tests)

- [ ] All amounts in cents (integers, not floats)
- [ ] Decimal precision tested
- [ ] Currency handling explicit
- [ ] Refund amounts verified against original charge

---

## Verification Commands

### Run All New Tests

```bash
# Phase 1 - Billing
pytest tests/integration/webhooks tests/integration/billing -v

# Phase 2 - Auth
pytest tests/unit/auth tests/integration/auth -v

# Phase 3 - Coverage
pytest tests/unit/services/test_task_scheduler.py \
       tests/unit/services/test_usage_history_service.py \
       tests/unit/tasks -v

# All F098 tests
pytest -k "refund or dispute or verification or rate_limit or scheduler" -v
```

### Verify Coverage Target

```bash
# Overall coverage
pytest tests/unit --cov=app --cov-report=term | grep "TOTAL"
# Expected: TOTAL ... 80%+

# Module-specific
pytest --cov=app/services/task_scheduler --cov-report=term-missing
pytest --cov=app/services/webhook_service --cov-report=term-missing
```

### Test Independence Check

```bash
# Run tests in random order
pytest tests/unit --random-order -v

# Run specific test in isolation
pytest tests/integration/webhooks/test_refund_webhooks.py::TestRefundWebhooks::test_charge_refunded_full_refund_success -v
```

---

## Gap Identification Process

### Step 1: Cross-Reference Deliverables

Compare DD-F098 deliverables against implemented tests:

```markdown
| Deliverable | File | Status | Notes |
|-------------|------|--------|-------|
| Refund webhook tests | test_refund_webhooks.py | ✅ | 6 scenarios |
| Dispute webhook tests | test_dispute_webhooks.py | ❌ | Missing |
| ... | ... | ... | ... |
```

### Step 2: Coverage Analysis

Run coverage and identify remaining low-coverage areas:

```bash
pytest tests/unit --cov=app --cov-report=html
# Open htmlcov/index.html
```

Flag any module still below 80%.

### Step 3: Edge Case Audit

For each test file, list tested vs missing edge cases:

```markdown
## test_refund_webhooks.py

### Tested:
- Full refund
- Partial refund
- Idempotency

### Missing:
- Multiple partial refunds
- Refund exceeding original amount
```

---

## Output: Final Readiness Report

Create a report with this structure:

```markdown
# F098 Test Enhancement - Final Readiness Report

## Summary
- **Overall Status**: READY / NOT READY
- **Coverage**: XX.XX% (target: 80%)
- **Tests Added**: XXX
- **Critical Gaps Remaining**: X

## Phase 1 (Billing) Status
- Refund Handling: ✅ / ❌
- Dispute Handling: ✅ / ❌
- Cancel Subscription: ✅ / ❌
- Amount Edge Cases: ✅ / ❌
- Stripe Error Handling: ✅ / ❌

## Phase 2 (Auth) Status
- Email Verification: ✅ / ❌
- Rate Limiting: ✅ / ❌
- Cookie Handling: ✅ / ❌
- Password Security: ✅ / ❌

## Phase 3 (Coverage) Status
- task_scheduler.py: XX% (target: 80%)
- usage_history_service.py: XX% (target: 80%)
- episode_tasks.py: XX% (target: 80%)

## Remaining Gaps
1. [Gap description and remediation]
2. [Gap description and remediation]

## Quality Issues Found
1. [Issue and fix required]
2. [Issue and fix required]

## Recommendations
- [Any additional work needed]

## Verification
- All tests pass: ✅ / ❌
- Coverage target met: ✅ / ❌
- No security issues: ✅ / ❌
- Production ready: ✅ / ❌
```

---

## Decision Criteria

### READY for Production

All of the following must be true:
- [ ] All Phase 1-3 deliverables implemented
- [ ] Overall coverage ≥ 80%
- [ ] All tests pass
- [ ] No critical gaps in billing/auth
- [ ] Test quality standards met

### NOT READY - Requires Remediation

If any of these are true:
- [ ] Missing webhook handlers (refund/dispute)
- [ ] Missing auth endpoint tests
- [ ] Coverage below 75%
- [ ] Tests fail or are flaky
- [ ] Money handling gaps exist

---

## Remediation Process

If gaps are found:

1. Document each gap with severity (CRITICAL/HIGH/MEDIUM)
2. Create specific remediation tasks
3. Assign back to appropriate agent (billing-tests, auth-tests, coverage-tests)
4. Re-review after remediation

---

## Quality Standards Reference

### Naming Convention
```
test_<function>_<scenario>_<expected_result>

# Examples:
test_refund_webhook_full_refund_updates_credits
test_login_rate_limited_returns_429
test_calculate_amount_negative_raises_error
```

### Assertion Standards
- Minimum 2 assertions per test
- Assert on return value AND side effects
- Use specific matchers, not just `is not None`

### Mock Standards
- Mock external services only
- Verify mock call arguments
- Use `AsyncMock` for async functions

---

## Notes

- This is the FINAL gate before production
- Any gaps found MUST be remediated before launch
- Quality over speed - don't approve incomplete work
- Document everything for future reference
