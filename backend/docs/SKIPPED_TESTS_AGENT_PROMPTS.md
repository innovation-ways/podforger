# Skipped Tests - Agent Launch Prompts

This document contains prompts to launch AI agents in parallel to implement the 57 skipped specification tests.

**Background**: These tests were written as specifications defining expected behavior. They are marked with `@pytest.mark.skip` until the corresponding methods are implemented.

**Goal**: Implement the missing methods/endpoints so all 57 tests pass.

---

## Agent 1: MinutePackageService Core (17 tests)

**File**: `tests/integration/services/test_minute_package_service_billing.py`
**Service**: `app/services/minute_package_service.py`

```
Implement missing methods in MinutePackageService to make all skipped tests pass.

CONTEXT:
- File: backend/tests/integration/services/test_minute_package_service_billing.py
- Service: backend/app/services/minute_package_service.py
- Tests are marked with @pytest.mark.skip - these define the expected behavior

METHODS TO IMPLEMENT:

1. get_package_by_name(name: str) -> MinutePackage | None
   - Look up package by name field
   - Return None if not found
   - Test: test_get_package_by_name

2. purchase_package(user_id: int, package_id: int, stripe_payment_id: str) -> MinutePackagePurchase
   - Create purchase record for user
   - Set expiration date (90 days from now)
   - Create usage record for the transaction
   - Tests: test_purchase_package, test_purchase_package_sets_expiration, test_purchase_multiple_packages

3. get_balance(user_id: int) -> dict with keys: total_minutes, package_minutes, subscription_minutes
   - Sum unexpired package minutes for user
   - Include subscription quota
   - Tests: test_get_balance, test_get_balance_empty, test_get_balance_after_consumption, test_get_package_balance_only

4. get_expiring_minutes(user_id: int, days: int) -> list of purchases expiring within days
   - Test: test_get_expiring_minutes

5. expire_old_minutes() -> int (count of expired)
   - Mark expired purchases as consumed
   - Test: test_expire_old_minutes

6. consume_minutes(user_id: int, minutes: int, episode_id: int) -> bool
   - Deduct from oldest packages first (FIFO)
   - Raise ValueError if insufficient balance
   - Create usage record
   - Tests: test_consume_minutes, test_consume_minutes_insufficient_balance, test_consume_minutes_creates_usage_record

7. price_per_minute(package_id: int) -> Decimal
   - Calculate price_cents / minutes
   - Test: test_price_per_minute

8. calculate_savings(package_id: int, base_price_per_minute: Decimal) -> Decimal
   - Calculate percentage savings vs base rate
   - Test: test_calculate_savings

9. validate_package_for_purchase(package_id: int) -> bool
   - Check if package is active and available
   - Tests: test_validate_package_active, test_validate_package_inactive

WORKFLOW:
1. Read the test file to understand exact expected behavior
2. Read the existing service implementation
3. Implement each method following TDD (test already exists)
4. Remove @pytest.mark.skip markers as you implement each method
5. Run tests to verify: pytest tests/integration/services/test_minute_package_service_billing.py -v

DO NOT create new test files. The tests already exist and define the specification.
```

---

## Agent 2: PricingService Tier & Calculations (13 tests)

**File**: `tests/integration/services/test_pricing_service_billing.py`
**Service**: `app/services/pricing_service.py`

```
Implement missing methods in PricingService for tier pricing and calculations.

CONTEXT:
- File: backend/tests/integration/services/test_pricing_service_billing.py
- Service: backend/app/services/pricing_service.py
- The entire test file has pytestmark skip - remove it when implementing
- Tests define expected method signatures and behavior

METHODS TO IMPLEMENT:

1. get_tier_pricing(tier_name: str) -> dict
   - Return pricing info: price_cents, monthly_minutes, display_name
   - Include annual pricing if available
   - Format display strings
   - Tests: test_get_tier_pricing, test_get_tier_pricing_includes_annual, test_get_tier_pricing_formats_display

2. calculate_price_per_minute(price_cents: int, minutes: int) -> Decimal
   - Handle division, return 0 for free tier
   - Tests: test_calculate_price_per_minute, test_calculate_price_per_minute_free_tier

3. calculate_annual_equivalent(monthly_price_cents: int) -> int
   - Convert monthly to annual (x12)
   - Test: test_calculate_annual_equivalent

4. calculate_monthly_equivalent(annual_price_cents: int) -> int
   - Convert annual to monthly (/12)
   - Test: test_calculate_monthly_equivalent

WORKFLOW:
1. Read test file - note the pytestmark at module level
2. Read existing PricingService implementation
3. Implement methods matching test expectations
4. Remove the module-level skip marker
5. Run: pytest tests/integration/services/test_pricing_service_billing.py::TestPricingServiceTierPricing -v
6. Run: pytest tests/integration/services/test_pricing_service_billing.py::TestPricingServiceCalculations -v
```

---

## Agent 3: PricingService Discounts & Proration (12 tests)

**File**: `tests/integration/services/test_pricing_service_billing.py`
**Service**: `app/services/pricing_service.py`

```
Implement discount and proration methods in PricingService.

CONTEXT:
- File: backend/tests/integration/services/test_pricing_service_billing.py
- Service: backend/app/services/pricing_service.py
- Working with Agent 2 on same file - coordinate on pytestmark removal

METHODS TO IMPLEMENT:

1. apply_discount(price_cents: int, discount_type: str, discount_value: Decimal) -> int
   - Support "percentage" and "fixed" discount types
   - Ensure result >= 0
   - Tests: test_apply_discount_percentage, test_apply_discount_fixed, test_apply_discount_minimum_zero

2. get_annual_discount() -> Decimal
   - Return configured annual billing discount (e.g., 0.17 for 17% off)
   - Test: test_get_annual_discount

3. calculate_proration(price_cents: int, days_remaining: int, total_days: int) -> int
   - Prorate price based on remaining days in billing period
   - Tests: test_calculate_proration_mid_period, test_calculate_proration_full_period, test_calculate_proration_period_end

4. calculate_upgrade_proration(current_price: int, new_price: int, days_remaining: int, total_days: int) -> int
   - Calculate prorated difference for plan upgrade
   - Test: test_calculate_upgrade_proration

5. compare_plans(current_plan_id: int, new_plan_id: int) -> dict
   - Return price_difference, is_upgrade, features_gained, features_lost
   - Tests: test_compare_plans, test_compare_plans_downgrade, test_compare_monthly_vs_annual

WORKFLOW:
1. Read test file for TestPricingServiceDiscounts, TestPricingServiceProration, TestPricingServiceComparison
2. Implement each method
3. Coordinate with Agent 2 - they handle tier/calculation tests
4. Run: pytest tests/integration/services/test_pricing_service_billing.py::TestPricingServiceDiscounts -v
5. Run: pytest tests/integration/services/test_pricing_service_billing.py::TestPricingServiceProration -v
6. Run: pytest tests/integration/services/test_pricing_service_billing.py::TestPricingServiceComparison -v
```

---

## Agent 4: PricingService Validation & Formatting (6 tests)

**File**: `tests/integration/services/test_pricing_service_billing.py`
**Service**: `app/services/pricing_service.py`

```
Implement validation and formatting methods in PricingService.

CONTEXT:
- File: backend/tests/integration/services/test_pricing_service_billing.py
- Service: backend/app/services/pricing_service.py
- Working with Agents 2 & 3 on same file

METHODS TO IMPLEMENT:

1. validate_price(price_cents: int, allow_zero: bool = True) -> bool
   - Return True if price is valid (>= 0, or > 0 if allow_zero=False)
   - Tests: test_validate_price_positive, test_validate_price_zero_allowed

2. validate_discount(discount_percent: Decimal) -> bool
   - Ensure 0 <= discount <= 100
   - Test: test_validate_discount_bounds

3. format_price(price_cents: int) -> str
   - Format as "$X.XX"
   - Handle zero as "$0.00"
   - Handle large values with commas
   - Tests: test_format_price_dollars, test_format_price_zero, test_format_price_large

4. format_savings(percentage: Decimal) -> str
   - Format as "Save X%"
   - Test: test_format_savings_percentage

WORKFLOW:
1. Read test file for TestPricingServiceValidation, TestPricingServiceFormatting
2. Implement simple validation and formatting utilities
3. After all agents complete, remove module-level skip marker
4. Run: pytest tests/integration/services/test_pricing_service_billing.py::TestPricingServiceValidation -v
5. Run: pytest tests/integration/services/test_pricing_service_billing.py::TestPricingServiceFormatting -v
```

---

## Agent 5: SubscriptionService Lifecycle & Cancellation (6 tests)

**File**: `tests/integration/services/test_subscription_service_billing.py`
**Service**: `app/services/subscription_service.py`

```
Implement subscription lifecycle and cancellation methods.

CONTEXT:
- File: backend/tests/integration/services/test_subscription_service_billing.py
- Service: backend/app/services/subscription_service.py
- Some test classes have @pytest.mark.skip - remove as you implement

METHODS TO IMPLEMENT:

1. update_subscription_status(subscription_id: int, status: str) -> UserSubscription
   - Update subscription status field
   - Validate status is valid enum value
   - Test: test_update_subscription_status

2. mark_subscription_canceled(subscription_id: int, cancel_at_period_end: bool = True) -> UserSubscription
   - Set canceled_at timestamp
   - If cancel_at_period_end, keep active until period ends
   - Tests: test_cancel_subscription_at_period_end

3. reactivate_subscription(subscription_id: int) -> UserSubscription
   - Clear canceled_at, resume subscription
   - Only works if still within billing period
   - Test: test_reactivate_canceled_subscription

WORKFLOW:
1. Read test file for TestSubscriptionServiceSubscriptionLifecycle and TestSubscriptionServiceCancellation
2. Read existing SubscriptionService implementation
3. Implement methods
4. Remove skip markers from implemented test classes
5. Run: pytest tests/integration/services/test_subscription_service_billing.py::TestSubscriptionServiceSubscriptionLifecycle -v
6. Run: pytest tests/integration/services/test_subscription_service_billing.py::TestSubscriptionServiceCancellation -v
```

---

## Agent 6: SubscriptionService Billing Interval & Grandfathering (6 tests)

**File**: `tests/integration/services/test_subscription_service_billing.py`
**Service**: `app/services/subscription_service.py`

```
Implement billing interval switching and grandfathered pricing.

CONTEXT:
- File: backend/tests/integration/services/test_subscription_service_billing.py
- Service: backend/app/services/subscription_service.py
- These are F082 annual subscription features

METHODS TO IMPLEMENT:

1. switch_billing_interval(user_id: int, new_interval: str) -> UserSubscription
   - Switch between "monthly" and "annual"
   - Handle proration or scheduling for period end
   - Tests: test_switch_monthly_to_annual, test_switch_annual_to_monthly_scheduled, test_switch_interval_no_subscription, test_switch_to_same_interval

2. apply_grandfathered_pricing(subscription: UserSubscription) -> int
   - If user has price_locked_until in future, use locked price
   - Otherwise use current plan price
   - Tests: test_apply_grandfathered_pricing, test_apply_current_pricing_without_lock

WORKFLOW:
1. Read test file for TestSubscriptionServiceBillingIntervalSwitch and TestSubscriptionServiceGrandfatheredPricing
2. Check SubscriptionPlan model for plan_group_id field
3. Implement switching logic
4. Remove skip markers
5. Run: pytest tests/integration/services/test_subscription_service_billing.py::TestSubscriptionServiceBillingIntervalSwitch -v
6. Run: pytest tests/integration/services/test_subscription_service_billing.py::TestSubscriptionServiceGrandfatheredPricing -v
```

---

## Agent 7: SubscriptionService Quota & Plan Grouping (5 tests)

**File**: `tests/integration/services/test_subscription_service_billing.py`
**Service**: `app/services/subscription_service.py`

```
Implement quota calculation and plan grouping methods.

CONTEXT:
- File: backend/tests/integration/services/test_subscription_service_billing.py
- Service: backend/app/services/subscription_service.py
- Related to F082 annual subscriptions

METHODS TO IMPLEMENT:

1. get_subscription_quota(user_id: int) -> int
   - Return monthly_minutes from active subscription plan
   - Return 0 if no active subscription
   - Test: test_get_subscription_quota

2. get_remaining_minutes(user_id: int) -> int
   - Calculate quota - consumed minutes for current period
   - Test: test_get_remaining_minutes

3. get_plan_variants(plan_id: int) -> list[SubscriptionPlan]
   - Get all plans in same plan_group (monthly + annual variants)
   - Test: test_get_plan_variants

4. get_alternate_interval_plan(plan_id: int) -> SubscriptionPlan | None
   - If given monthly plan, return annual variant (and vice versa)
   - Test: test_get_alternate_interval_plan

WORKFLOW:
1. Read test file for TestSubscriptionServiceQuotaCalculation and TestSubscriptionServicePlanGrouping
2. Check how plan_group_id links plans together
3. Implement methods
4. Remove skip markers
5. Run: pytest tests/integration/services/test_subscription_service_billing.py::TestSubscriptionServiceQuotaCalculation -v
6. Run: pytest tests/integration/services/test_subscription_service_billing.py::TestSubscriptionServicePlanGrouping -v
```

---

## Agent 8: Feature Gates API (2 tests)

**File**: `tests/integration/api/test_feature_gates.py`
**Endpoints**: Podcast PATCH and episode generation

```
Implement read-only podcast enforcement on API endpoints.

CONTEXT:
- File: backend/tests/integration/api/test_feature_gates.py
- Tests: test_readonly_podcast_update_blocked, test_readonly_podcast_episode_generation_blocked
- Podcasts have is_readonly field - need to enforce in API

ENDPOINTS TO UPDATE:

1. PATCH /api/v1/user-podcasts/{podcast_id}
   - Check if podcast.is_readonly before allowing update
   - Return 403 Forbidden if readonly
   - Test: test_readonly_podcast_update_blocked

2. POST /api/v1/user-podcasts/{podcast_id}/episodes (or similar episode generation endpoint)
   - Check if podcast.is_readonly before generating episode
   - Return 403 Forbidden if readonly
   - Test: test_readonly_podcast_episode_generation_blocked

WORKFLOW:
1. Read test file to understand expected error responses
2. Find the PATCH endpoint in backend/app/api/v1/user_podcasts.py
3. Find episode generation endpoint
4. Add is_readonly checks with proper 403 responses
5. Remove skip markers from tests
6. Run: pytest tests/integration/api/test_feature_gates.py -v
```

---

## Summary Table

| Agent | Tests | File | Focus Area |
|-------|-------|------|------------|
| 1 | 17 | test_minute_package_service_billing.py | Package purchase, balance, consumption |
| 2 | 13 | test_pricing_service_billing.py | Tier pricing, calculations |
| 3 | 12 | test_pricing_service_billing.py | Discounts, proration |
| 4 | 6 | test_pricing_service_billing.py | Validation, formatting |
| 5 | 6 | test_subscription_service_billing.py | Lifecycle, cancellation |
| 6 | 6 | test_subscription_service_billing.py | Interval switching, grandfathering |
| 7 | 5 | test_subscription_service_billing.py | Quota, plan grouping |
| 8 | 2 | test_feature_gates.py | Read-only podcast enforcement |
| **Total** | **57** | | |

## Verification Command

After all agents complete, run:
```bash
source .venv/bin/activate && pytest tests/integration/ -v --tb=short 2>&1 | grep -E "PASSED|FAILED|SKIPPED|ERROR"
```

Expected: 0 skipped tests (all 57 should now pass)
