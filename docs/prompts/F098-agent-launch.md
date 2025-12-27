# F098 Test Enhancement - Agent Launch Commands

**Feature**: F098 Test Suite Enhancement for Production Readiness
**Total Phases**: 4
**Estimated Total Time**: 16-24 hours

---

## Execution Order

```
┌─────────────────────────────────────────────────────────────┐
│  PHASE 1: billing-tests     (CRITICAL)    4-6 hours        │
│  ↓                                                          │
│  PHASE 2: auth-tests        (HIGH)        2-3 hours        │
│  ↓                          (can run parallel with Phase 1) │
│  PHASE 3: coverage-tests    (MEDIUM)      8-12 hours       │
│  ↓                                                          │
│  PHASE 4: test-reviewer     (REQUIRED)    2-3 hours        │
│           (must wait for Phases 1-3)                        │
└─────────────────────────────────────────────────────────────┘
```

---

## Phase 1: Billing Tests (CRITICAL)

**Priority**: CRITICAL - Blocks production payment processing
**Agent Type**: quality-engineer
**Duration**: 4-6 hours

### Launch Command

```
Implement billing and payment tests for PodForger as specified in F098.

## Reference Documents
- Design Document: docs/design/DD-F098-Tests-Enhancement.md
- Implementation Prompt: docs/prompts/F098-billing-tests-prompt.md

## Your Task
Read the implementation prompt thoroughly and implement all required test deliverables:

1. Refund webhook tests (tests/integration/webhooks/test_refund_webhooks.py)
2. Dispute webhook tests (tests/integration/webhooks/test_dispute_webhooks.py)
3. Cancel subscription API tests
4. Amount edge case tests (tests/integration/billing/test_amount_edge_cases.py)
5. Stripe error handling tests
6. Concurrent operation tests

## Key Requirements
- If webhook handlers for refunds/disputes don't exist, implement them in webhook_service.py
- All money amounts must be in cents (integers)
- Every test must have meaningful assertions
- Follow existing test patterns in the codebase

## Success Criteria
- All webhook events have handlers and tests
- Cancel subscription API has 100% coverage
- Amount calculations tested for precision
- Coverage for billing modules ≥ 85%
- All tests pass: pytest tests/integration/webhooks tests/integration/billing -v

## Do NOT
- Modify production code except to add missing handlers
- Skip any deliverable from the prompt
- Create tests without assertions
- Use real Stripe API calls (use mocks)

Start by reading the prompt file, then analyze existing billing code and tests before implementing.
```

---

## Phase 2: Auth Tests (HIGH)

**Priority**: HIGH - Security hardening required
**Agent Type**: quality-engineer
**Duration**: 2-3 hours
**Note**: Can run in parallel with Phase 1

### Launch Command

```
Implement authentication and security tests for PodForger as specified in F098.

## Reference Documents
- Design Document: docs/design/DD-F098-Tests-Enhancement.md
- Implementation Prompt: docs/prompts/F098-auth-tests-prompt.md

## Your Task
Read the implementation prompt thoroughly and implement all required test deliverables:

1. Email verification endpoint tests (tests/integration/auth/test_email_verification.py)
2. Rate limiting tests (tests/unit/auth/test_rate_limiting.py)
3. NextAuth cookie fallback tests
4. Password compatibility tests
5. Concurrent auth operation tests

## Key Requirements
- Test both resend_verification_email and verify_email endpoints
- Rate limiting tests must verify actual blocking behavior
- Cookie tests must cover all three fallback names
- No security-sensitive data in test outputs

## Success Criteria
- resend_verification_email has 100% coverage
- verify_email has 100% coverage
- Rate limiting tested on forgot_password and login
- Cookie fallback sequence fully tested
- Coverage for auth modules ≥ 90%
- All tests pass: pytest tests/unit/auth tests/integration/auth -v

## Do NOT
- Log actual passwords or tokens
- Use real time delays (mock time)
- Skip rate limiting verification
- Create flaky timing-dependent tests

Start by reading the prompt file, then analyze existing auth code and tests before implementing.
```

---

## Phase 3: Coverage Improvement (MEDIUM)

**Priority**: MEDIUM - Overall confidence improvement
**Agent Type**: quality-engineer
**Duration**: 8-12 hours
**Note**: Can run in parallel with Phases 1-2

### Launch Command

```
Improve test coverage across PodForger modules to reach 80% target as specified in F098.

## Reference Documents
- Design Document: docs/design/DD-F098-Tests-Enhancement.md
- Implementation Prompt: docs/prompts/F098-coverage-tests-prompt.md

## Your Task
Read the implementation prompt thoroughly and improve coverage for these modules:

Priority 1 (Critical - below 60%):
1. task_scheduler.py (23.92% → 80%)
2. usage_history_service.py (55.22% → 80%)
3. classification_tasks.py (56.58% → 80%)

Priority 2 (Below target - 60-80%):
4. episode_tasks.py (60.99% → 80%)
5. stripe_service.py (78.57% → 80%)

Priority 3 (Missing tests):
6. episode_metrics.py (create tests)
7. billing models (create tests)

## Key Requirements
- Use coverage reports to identify specific uncovered lines
- Tests must verify behavior, not just execute lines
- Focus on highest-impact modules first
- Read source code before writing tests

## Success Criteria
- Overall coverage ≥ 80%
- All listed modules ≥ 80%
- No module below 60%
- All tests pass: pytest tests/unit --cov=app --cov-fail-under=80

## Verification Command
pytest tests/unit --cov=app --cov-report=term | grep "TOTAL"

## Do NOT
- Write tests just to increase coverage numbers
- Skip assertion verification
- Create order-dependent tests
- Duplicate tests that exist in integration tests

Start by running coverage to identify exact lines needing tests, then implement systematically.
```

---

## Phase 4: Test Review and Verification (REQUIRED)

**Priority**: REQUIRED - Final quality gate
**Agent Type**: code-reviewer
**Duration**: 2-3 hours
**Dependencies**: Must run AFTER Phases 1-3 complete

### Launch Command

```
Review and verify all F098 test implementations as the final quality gate before production.

## Reference Documents
- Design Document: docs/design/DD-F098-Tests-Enhancement.md
- Review Prompt: docs/prompts/F098-test-reviewer-prompt.md

## Your Task
You are the final quality gate. Review all test implementations from Phases 1-3:

1. Verify completeness against DD-F098 deliverables
2. Check test quality (assertions, independence, edge cases)
3. Run all tests and verify they pass
4. Verify coverage target (80%) is met
5. Identify any remaining gaps
6. Produce final readiness report

## Files to Review

Phase 1 (Billing):
- tests/integration/webhooks/test_refund_webhooks.py
- tests/integration/webhooks/test_dispute_webhooks.py
- tests/integration/billing/test_amount_edge_cases.py
- tests/integration/billing/test_concurrent_operations.py

Phase 2 (Auth):
- tests/integration/auth/test_email_verification.py
- tests/unit/auth/test_rate_limiting.py
- Enhancements to test_nextauth.py, test_password_validation.py

Phase 3 (Coverage):
- tests/unit/services/test_task_scheduler.py
- tests/unit/services/test_usage_history_service.py
- tests/unit/tasks/test_classification_tasks.py
- tests/unit/tasks/test_episode_tasks.py

## Quality Criteria
- Every test has meaningful assertions (not just "not None")
- Tests are independent (run in any order)
- Edge cases covered
- No security-sensitive data logged
- Money handling uses integers (cents)

## Verification Commands
pytest tests/integration/webhooks tests/integration/billing -v
pytest tests/unit/auth tests/integration/auth -v
pytest tests/unit --cov=app --cov-report=term

## Output Required
Create a final readiness report in claudedocs/F098-test-enhancement-final-report.md with:
- Overall status (READY / NOT READY)
- Coverage percentage achieved
- Any remaining gaps with severity
- Quality issues found
- Recommendations

## Decision
- If READY: Document approval for production
- If NOT READY: List specific remediation tasks with assignments

This is the FINAL gate. Do not approve incomplete or low-quality work.
```

---

## Quick Reference

| Phase | Agent Command | Duration | Parallel OK? |
|-------|---------------|----------|--------------|
| 1 | `quality-engineer` | 4-6h | Yes |
| 2 | `quality-engineer` | 2-3h | Yes (with Phase 1) |
| 3 | `quality-engineer` | 8-12h | Yes (with Phase 1-2) |
| 4 | `code-reviewer` | 2-3h | No (wait for 1-3) |

---

## Monitoring Progress

After launching each agent, you can check progress:

```bash
# Check test files created
ls -la tests/integration/webhooks/
ls -la tests/integration/billing/
ls -la tests/integration/auth/

# Check coverage improvement
cd backend && source .venv/bin/activate
pytest tests/unit --cov=app --cov-report=term | grep "TOTAL"

# Run specific test suites
pytest tests/integration/webhooks -v
pytest tests/unit/auth -v
```

---

## Troubleshooting

### Agent stuck on implementation
- Check if required handlers exist in source code
- Verify test infrastructure (conftest.py, fixtures) is available

### Tests failing
- Check database fixtures are properly set up
- Verify mocks are correctly configured
- Ensure async tests use proper async fixtures

### Coverage not improving
- Verify tests are running against correct module
- Check for test collection issues
- Ensure tests actually execute the target code paths
