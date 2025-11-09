# Code Review Prompt: F047-Part2 - Stripe Integration Services & Business Logic

**Design Document**: `docs/design/F047-Part2-Services-Business-Logic.md`
**Implementation Report**: `docs/reports/F047-Part2-implementation-report.md`

---

## 5-Stage Review Process

### Stage 1: Service Implementation ⚠️ CRITICAL

```markdown
[ ] 1.1 All 6 Services Exist
    - backend/app/services/customer_service.py
    - backend/app/services/payment_method_service.py
    - backend/app/services/subscription_service.py
    - backend/app/services/invoice_service.py
    - backend/app/services/usage_tracking_service.py
    - backend/app/services/webhook_handler_service.py

[ ] 1.2 CustomerService Complete (3 methods, 17 tests)
    - create_stripe_customer() implemented
    - get_or_create_customer() implemented
    - update_stripe_customer() implemented
    - All methods have docstrings
    - Error handling complete

[ ] 1.3 PaymentMethodService Complete (4 methods, 29 tests)
    - add_payment_method() - Attaches to Stripe customer
    - set_default_payment_method() - Updates Stripe + database
    - remove_payment_method() - Detaches from Stripe
    - list_payment_methods() - Returns user's cards

[ ] 1.4 SubscriptionService Complete (7 methods, 58 tests)
    - create_subscription() - Free + paid plans
    - get_user_subscription() - Active sub only
    - upgrade_subscription() - Immediate proration
    - downgrade_subscription() - At period end
    - cancel_subscription() - Immediate or period end
    - reactivate_subscription() - Before period ends
    - sync_subscription_from_stripe() - Called by webhooks

[ ] 1.5 InvoiceService Complete (3 methods, 17 tests)
    - list_invoices() - Paginated
    - get_invoice() - Single invoice
    - sync_invoice_from_stripe() - Called by webhooks

[ ] 1.6 UsageTrackingService Complete (5 methods, 40 tests)
    - record_episode_generation() - Episode + minutes
    - record_podcast_creation() - Podcast count
    - get_usage_summary() - Current period stats
    - check_quota_exceeded() - Enforce limits
    - sync_usage_to_stripe() - Metered billing

[ ] 1.7 WebhookHandlerService Complete (18 methods, 44 tests)
    - verify_webhook_signature() - Security CRITICAL
    - handle_webhook_event() - Routes events
    - 16 individual event handlers implemented
    - All handlers call appropriate services
    - Webhook events logged to database
```

**Auto-Fail**: Any service missing, incomplete, or has stub methods
**Severity**: CRITICAL 🔴

---

### Stage 2: TDD Compliance ⚠️ CRITICAL

```markdown
[ ] 2.1 Test Coverage >= 85%
    Run: pytest --cov=app.services --cov-report=term-missing
    Verify: Coverage >= 85%

[ ] 2.2 All Unit Tests Pass (213+ tests)
    Run: pytest tests/unit/services/ -v
    Expected: 213+ tests, 0 failures

[ ] 2.3 All Integration Tests Pass (15+ tests)
    Run: pytest tests/integration/test_stripe_services_integration.py -v -m integration
    Expected: 15+ tests, 0 failures
    Note: Requires Stripe test API key

[ ] 2.4 Test Quality
    - Tests follow AAA pattern
    - Mocking used for Stripe API calls (unit tests)
    - Real Stripe API used (integration tests only)
    - Edge cases covered (errors, retries, concurrency)

[ ] 2.5 Specific Test Verification
    - Webhook signature verification tested (security critical)
    - Stripe API error translation tested
    - Quota enforcement tested
    - Subscription lifecycle tested end-to-end
    - Payment method removal tested (prevent default removal)
```

**Auto-Fail**: Coverage < 85%, any failing tests, security tests missing
**Severity**: CRITICAL 🔴

---

### Stage 3: Stripe Integration ⚠️ HIGH

```markdown
[ ] 3.1 Stripe API Calls Correct
    - Customer.create() called with correct parameters
    - Subscription.create() includes metadata
    - PaymentMethod.attach() before storing in database
    - Subscription.modify() for upgrades/downgrades
    - Webhook signature verification using correct secret

[ ] 3.2 Error Handling
    - All Stripe API calls wrapped in try/except
    - stripe.error.* exceptions caught
    - User-friendly error messages via translate_stripe_error()
    - Retry logic for transient errors (APIConnectionError)
    - Database rollback on errors

[ ] 3.3 Idempotency
    - get_or_create_customer() idempotent
    - Webhook events check duplicate stripe_event_id
    - Subscription creation checks for existing active sub
    - Payment method attachment handles already-attached

[ ] 3.4 Stripe-Database Sync
    - Subscriptions synced from Stripe (status, period dates)
    - Invoices synced from Stripe (amount, status, URLs)
    - Payment methods detached from Stripe when removed
    - Customer deleted in Stripe handled gracefully
```

**Auto-Fail**: Incorrect Stripe API usage, missing error handling, no idempotency
**Severity**: HIGH 🟠

---

### Stage 4: Security & Data Integrity ⚠️ CRITICAL

```markdown
[ ] 4.1 Webhook Security
    - verify_webhook_signature() called for ALL webhooks
    - Uses settings.STRIPE_WEBHOOK_SECRET
    - Raises WebhookSignatureError on failure
    - Logs signature verification failures

[ ] 4.2 User Isolation
    - Subscription operations verify user ownership
    - Payment method operations check user_id
    - Cannot modify other user's resources

[ ] 4.3 Payment Method Security
    - NEVER stores full card numbers
    - Only stores last4, brand, exp_month, exp_year
    - Cannot remove default PM if other PMs exist

[ ] 4.4 Quota Enforcement
    - check_quota_exceeded() called before operations
    - Free plan limits enforced (1 podcast, 5 episodes/month)
    - Unlimited plans (None) handled correctly

[ ] 4.5 Sensitive Data
    - No Stripe API keys hardcoded
    - No customer data in logs (except IDs)
    - Error messages don't expose internals
```

**Auto-Fail**: Webhook signature not verified, user isolation broken, card data stored
**Severity**: CRITICAL 🔴

---

### Stage 5: Code Quality ⚠️ MEDIUM

```markdown
[ ] 5.1 Linting Clean
    Run: ruff check backend/app/services/
    Expected: 0 errors

[ ] 5.2 Type Checking Clean
    Run: mypy backend/app/services/
    Expected: 0 errors

[ ] 5.3 Documentation
    - All public methods have Google-style docstrings
    - Parameters documented
    - Return values documented
    - Exceptions documented
    - Examples provided for complex methods

[ ] 5.4 Logging
    - structlog used throughout
    - Structured logging (not f-strings in logs)
    - Key operations logged (create, update, delete)
    - Errors logged with context

[ ] 5.5 Code Organization
    - One class per file (service classes)
    - Exceptions in exceptions.py
    - Utils in stripe_utils.py
    - No duplicate code
```

**Severity**: MEDIUM 🟡

---

## Review Decision Criteria

### PASS ✅ if:
- Stage 1: All 6 services complete (CRITICAL)
- Stage 2: Tests >= 85% coverage, all passing (CRITICAL)
- Stage 3: Stripe integration correct (HIGH)
- Stage 4: Security verified (CRITICAL)
- Stage 5: Minor issues only (MEDIUM)

### FAIL ❌ if:
- Any service incomplete or missing
- Test coverage < 85%
- Any tests failing
- Webhook signature verification missing
- User isolation broken
- Card data stored

---

## Review Report Template

```markdown
# Code Review Report: F047-Part2

**Decision**: PASS ✅ / FAIL ❌

## Issue Summary
| Severity | Count |
|----------|-------|
| CRITICAL | X |
| HIGH     | X |
| MEDIUM   | X |
| LOW      | X |

## Stage Results
- Stage 1 (Service Implementation): PASS/FAIL
- Stage 2 (TDD Compliance): PASS/FAIL
- Stage 3 (Stripe Integration): PASS/FAIL
- Stage 4 (Security): PASS/FAIL
- Stage 5 (Code Quality): PASS/FAIL

## Critical Issues
[List with fix instructions]

## Test Results
```
Total: XX
Passed: XX
Failed: XX
Coverage: XX%
```

## Next Steps
If PASS: Proceed to Part 3
If FAIL: Fix issues and re-review
```
