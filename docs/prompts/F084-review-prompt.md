# F084 Code Review Prompt

## Context

You are reviewing the implementation of **A La Carte Minute Packages** (F084) for PodForger. This feature adds database-driven minute packages and Stripe Checkout integration.

**Design Document**: `docs/design/DD-F084-Minute-Packages.md`

**READ THE DESIGN DOCUMENT COMPLETELY BEFORE REVIEWING.**

---

## Review Scope

### Files to Review

**Backend (New)**:
- `backend/alembic/versions/2025_12_06_1400_f084_minute_packages.py`
- `backend/app/models/minute_package.py`
- `backend/app/services/minute_package_service.py`
- `backend/app/schemas/billing.py` (additions)
- `backend/app/api/v1/billing.py` (modifications)

**Backend (Tests)**:
- `backend/tests/unit/models/test_minute_package.py`
- `backend/tests/unit/services/test_minute_package_service.py`
- `backend/tests/integration/api/test_billing_packages_api.py`

**Frontend (New)**:
- `frontend/components/billing/PackageCard.tsx`
- `frontend/components/billing/PackageSelector.tsx`
- `frontend/components/billing/index.ts`

**Frontend (Modified)**:
- `frontend/app/(dashboard)/dashboard/settings/billing/page.tsx`
- `frontend/lib/api/billing.ts`
- `frontend/src/types/billing.ts`

**Frontend (Tests)**:
- `frontend/tests/unit/components/billing/PackageCard.test.tsx`
- `frontend/tests/unit/components/billing/PackageSelector.test.tsx`
- `frontend/tests/e2e/specs/billing-packages.spec.ts`

**Documentation**:
- `docs/db_datamodel.md` (updates)
- `docs/api-design.md` (updates)

---

## Critical Verification Checklists

### 1. Database Migration Verification ⚠️ CRITICAL

```markdown
[ ] Migration file exists with correct naming convention
[ ] upgrade() creates minute_packages table with ALL columns:
    - package_id (PK)
    - name (UNIQUE)
    - display_name
    - description
    - minutes
    - price_cents
    - currency (default 'usd')
    - savings_percent
    - is_popular (default false)
    - expires_months (default 12)
    - is_active (default true)
    - sort_order (default 0)
    - stripe_price_id
    - created_at
    - updated_at
[ ] All CHECK constraints created:
    - ck_minute_packages_minutes_positive
    - ck_minute_packages_price_positive
    - ck_minute_packages_expires_positive
    - ck_minute_packages_savings_range
[ ] Partial index created: idx_minute_packages_active
[ ] downgrade() properly drops everything
[ ] Default packages seeded (starter, standard, bulk)
[ ] payment_methods table marked as DEPRECATED
[ ] Migration tested: alembic upgrade head && alembic downgrade -1
```

**Auto-Fail Criteria**:
- ❌ Missing any column from design
- ❌ Missing any constraint
- ❌ downgrade() doesn't fully reverse upgrade()
- ❌ Seed data missing

### 2. API Endpoint Verification ⚠️ CRITICAL

```markdown
[ ] GET /api/v1/billing/packages implemented
    - Returns only active packages
    - Ordered by sort_order
    - Includes all response fields from schema
    - No authentication required (public)

[ ] POST /api/v1/billing/packages/{id}/checkout implemented
    - Requires authentication
    - Returns 404 for invalid/inactive package
    - Creates Stripe Checkout session with correct metadata:
        - type: "minute_package"
        - user_id: string
        - package_id: string
        - minutes: string
    - Returns checkout_url and session_id

[ ] Removed/deprecated endpoints:
    - GET /billing/payment-methods
    - POST /billing/payment-methods
    - DELETE /billing/payment-methods/{id}
    - POST /billing/payment-methods/{id}/default
    - POST /billing/minutes/purchase

[ ] Webhook handler updated for checkout.session.completed
    - Checks metadata.type === "minute_package"
    - Creates usage_record with record_type='purchase'
    - Creates invoice record
    - Idempotent (handles duplicate events)
```

**Auto-Fail Criteria**:
- ❌ Checkout endpoint missing authentication
- ❌ Metadata not passed to Stripe
- ❌ Webhook doesn't create usage_record
- ❌ Old purchase endpoint still active

### 3. Model Verification ⚠️ HIGH

```markdown
[ ] MinutePackage model matches migration schema
[ ] All fields have correct types and defaults
[ ] price_per_minute property implemented correctly
[ ] price_display property formats as "$X.XX"
[ ] __repr__ provides useful debug info
[ ] Model exported in __init__.py
```

### 4. Service Verification ⚠️ HIGH

```markdown
[ ] MinutePackageService.list_active_packages()
    - Filters by is_active=True
    - Orders by sort_order

[ ] MinutePackageService.get_package_by_id()
    - Returns None for non-existent package

[ ] MinutePackageService.process_purchase()
    - Creates usage_record with correct fields
    - Sets expires_at based on package.expires_months
    - Creates invoice record
    - Logs purchase details
```

### 5. Schema Verification ⚠️ HIGH

```markdown
[ ] MinutePackageResponse includes all fields
[ ] MinutePackageListResponse wraps packages array
[ ] PackageCheckoutRequest validates success_url and cancel_url
[ ] PackageCheckoutResponse includes checkout_url and session_id
```

### 6. Frontend Component Verification ⚠️ HIGH

```markdown
[ ] PackageCard renders all package info:
    - Display name
    - Description
    - Price display
    - Price per minute
    - Minutes
    - Expiration months
    - Popular badge (when is_popular=true)
    - Savings badge (when savings_percent set)

[ ] PackageCard handles:
    - Loading state (shows "Processing...")
    - Disabled state during loading
    - onClick calls onPurchase with packageId

[ ] PackageSelector:
    - Fetches packages on mount
    - Shows loading skeletons
    - Shows error state
    - Handles checkout flow
    - Redirects to Stripe on success

[ ] Billing page:
    - Shows current plan section
    - Shows package selector
    - Shows "Manage Billing" button
    - Handles success/cancelled URL params
```

### 7. Test Coverage Verification ⚠️ CRITICAL

```markdown
[ ] Backend unit tests:
    - MinutePackage model tests
    - MinutePackageService tests
    - Billing schema tests

[ ] Backend integration tests:
    - GET /billing/packages endpoint
    - POST /billing/packages/{id}/checkout endpoint
    - Webhook handling

[ ] Frontend unit tests:
    - PackageCard rendering tests
    - PackageCard interaction tests
    - PackageSelector loading/error states
    - PackageSelector checkout flow

[ ] E2E tests:
    - Package cards visible
    - Popular badge visible
    - Manage billing button works
    - Success/cancelled params handled

[ ] Coverage >= 85% for new code
```

**Auto-Fail Criteria**:
- ❌ Test coverage < 85%
- ❌ Any tests failing
- ❌ Critical paths not tested
- ❌ Error handling not tested

### 8. Security Verification ⚠️ HIGH

```markdown
[ ] Checkout endpoint requires authentication
[ ] Stripe webhook signature verified
[ ] No sensitive data logged (card numbers, etc.)
[ ] User can only checkout for themselves
[ ] Package price from database, not from request
[ ] Webhook idempotent (no double-charging)
```

**Auto-Fail Criteria**:
- ❌ Authentication bypass
- ❌ Webhook signature not verified
- ❌ Price can be manipulated by client

### 9. Documentation Verification ⚠️ HIGH

```markdown
[ ] docs/db_datamodel.md updated:
    - minute_packages table documented
    - Table count updated (Payment & Subscription)
    - payment_methods marked DEPRECATED

[ ] docs/api-design.md updated:
    - GET /billing/packages documented
    - POST /billing/packages/{id}/checkout documented
    - Removed endpoints marked DEPRECATED
```

**Auto-Fail Criteria**:
- ❌ db_datamodel.md not updated
- ❌ api-design.md not updated

---

## Code Quality Checks

### Python (Backend)

```bash
cd backend

# Linting
ruff check app/models/minute_package.py
ruff check app/services/minute_package_service.py
ruff check app/api/v1/billing.py

# Type checking
mypy app/models/minute_package.py
mypy app/services/minute_package_service.py
mypy app/api/v1/billing.py

# Tests
pytest tests/unit/models/test_minute_package.py -v
pytest tests/unit/services/test_minute_package_service.py -v
pytest tests/integration/api/test_billing_packages_api.py -v

# Coverage
pytest tests/ -k "f084 or minute_package" --cov=app --cov-report=term-missing
```

### TypeScript (Frontend)

```bash
cd frontend

# Type checking
npm run type-check

# Linting
npm run lint

# Tests
npm run test -- --testPathPattern="billing"

# E2E
npm run test:e2e -- billing-packages.spec.ts
```

---

## Severity Levels

### CRITICAL 🔴 (Must Fix Before Merge)

- Missing database migration
- Missing/broken authentication
- Price manipulation vulnerability
- Webhook not creating usage records
- Test coverage < 85%
- Missing documentation updates

### HIGH 🟠 (Should Fix Before Merge)

- Missing model properties
- Incomplete error handling
- Missing loading states
- Missing accessibility attributes
- Inconsistent naming

### MEDIUM 🟡 (Can Defer)

- Code style issues
- Missing edge case tests
- Suboptimal query patterns
- Minor UI polish

### LOW ⚪ (Nice to Have)

- Refactoring suggestions
- Alternative approaches
- Documentation improvements

---

## Review Decision

**PASS Criteria**:
- ✅ Zero CRITICAL issues
- ✅ Zero unresolved HIGH issues
- ✅ All checklists complete
- ✅ All tests pass
- ✅ Documentation updated

**FAIL Criteria**:
- ❌ Any CRITICAL issue
- ❌ Any unresolved HIGH issue

---

## Report Template

Generate review report at: `docs/reports/F084-code-review-report.md`

```markdown
# F084 Code Review Report

**Feature**: A La Carte Minute Packages
**Reviewer**: [Name]
**Date**: YYYY-MM-DD
**Decision**: PASS / FAIL

## Summary

[2-3 sentence summary of implementation quality]

## Checklist Results

| Checklist | Status | Notes |
|-----------|--------|-------|
| Database Migration | ✅/❌ | |
| API Endpoints | ✅/❌ | |
| Model | ✅/❌ | |
| Service | ✅/❌ | |
| Schemas | ✅/❌ | |
| Frontend Components | ✅/❌ | |
| Test Coverage | ✅/❌ | X% |
| Security | ✅/❌ | |
| Documentation | ✅/❌ | |

## Issues Found

### CRITICAL 🔴

[List any critical issues - must be zero for PASS]

### HIGH 🟠

[List high priority issues - must be resolved for PASS]

### MEDIUM 🟡

[List medium priority issues - tracked for follow-up]

### LOW ⚪

[List low priority suggestions]

## Test Results

```
[Paste test output summary]
```

## Coverage Report

```
[Paste coverage summary]
```

## Recommendations

[Any recommendations for improvement or follow-up tasks]

## Conclusion

[Final decision with justification]
```
