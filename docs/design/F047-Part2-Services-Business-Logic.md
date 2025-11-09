# Design Document: F047-Part2 - Stripe Integration: Services & Business Logic

**Feature ID**: F047-Part2
**Feature Name**: Stripe Integration - Backend Services & Business Logic
**Priority**: HIGH
**Effort Estimate**: Large (4-5 days)
**Dependencies**: F047-Part1 (Database & Models) MUST be complete
**Phase**: 4 - Payments & Monetization
**Created**: 2025-11-09
**Status**: Ready for Implementation

---

## 1. Overview

### 1.1 Purpose

Implement comprehensive business logic layer for Stripe integration including subscription management, payment methods, customer operations, invoicing, usage tracking, and webhook event handling.

### 1.2 Problem Statement

**Current State**:
- Database schema exists (Part 1) but NO business logic
- Cannot create/manage subscriptions
- Cannot handle Stripe webhooks
- Cannot track usage or enforce quotas
- No integration with Stripe API

**Consequences**:
- Database models unusable without services
- Frontend has no backend to call
- Stripe events ignored (subscriptions won't sync)
- Users can't subscribe or manage billing

### 1.3 Goals

**Primary Goals**:
- Implement 6 core services with complete business logic
- Enable full subscription lifecycle management (create, upgrade, downgrade, cancel, reactivate)
- Handle 16+ Stripe webhook events automatically
- Track usage for quota enforcement
- Provide clean service interfaces for API layer (Part 3)
- Achieve 85%+ test coverage for all services

**Secondary Goals**:
- Graceful error handling with user-friendly messages
- Retry logic for transient Stripe API failures
- Idempotent operations where applicable
- Observability (structured logging)

### 1.4 Non-Goals

- **API endpoint implementation** (Part 3)
- **Frontend UI** (Part 4)
- **Stripe SDK initialization** (Part 1 - already done)
- **Database models** (Part 1 - already done)
- **Email notifications** (future enhancement)

### 1.5 Success Criteria

✅ 6 service classes implemented with all methods
✅ Subscription lifecycle fully functional (create, change, cancel, reactivate)
✅ Payment method management complete (add, set default, remove)
✅ Customer creation and sync working
✅ Invoice syncing from Stripe functional
✅ Usage tracking and quota checking operational
✅ Webhook handler processes 16+ event types
✅ 85%+ test coverage for all services
✅ Error handling comprehensive (Stripe API errors → user-friendly messages)
✅ All service methods have complete docstrings
✅ Integration tests pass (real Stripe test mode API calls)

---

## 2. Service Architecture

### 2.1 Service Layer Overview

```
┌─────────────────────────────────────────────────────────┐
│                    API LAYER (Part 3)                    │
│                  FastAPI Endpoints                       │
└─────────────────────┬───────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────┐
│                  SERVICE LAYER (Part 2)                  │
├─────────────────────────────────────────────────────────┤
│                                                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐ │
│  │ Subscription │  │   Payment    │  │   Customer   │ │
│  │   Service    │  │    Method    │  │   Service    │ │
│  │              │  │   Service    │  │              │ │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘ │
│         │                  │                  │         │
│  ┌──────▼───────┐  ┌──────▼───────┐  ┌──────▼───────┐ │
│  │   Invoice    │  │    Usage     │  │   Webhook    │ │
│  │   Service    │  │   Tracking   │  │   Handler    │ │
│  │              │  │   Service    │  │   Service    │ │
│  └──────────────┘  └──────────────┘  └──────────────┘ │
│                                                          │
└─────────────────────┬───────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────┐
│                  DATABASE LAYER (Part 1)                 │
│         SQLAlchemy Models + PostgreSQL                   │
└─────────────────────────────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────┐
│                  STRIPE API (External)                   │
│            stripe-python SDK v8.0.0                      │
└─────────────────────────────────────────────────────────┘
```

### 2.2 Service Dependencies

**Subscription Service** depends on:
- Customer Service (create Stripe customer)
- Payment Method Service (validate default payment method)
- Database models (Subscription, SubscriptionPlan, User)

**Payment Method Service** depends on:
- Customer Service (ensure customer exists)
- Database models (PaymentMethod, User)

**Customer Service** depends on:
- Database models (User)
- Stripe API (create/update customer)

**Invoice Service** depends on:
- Database models (Invoice, Subscription)
- Stripe API (retrieve invoices)

**Usage Tracking Service** depends on:
- Subscription Service (get current subscription)
- Database models (UsageRecord, Subscription)

**Webhook Handler Service** depends on:
- ALL other services (calls appropriate service based on event type)
- Database models (StripeWebhookEvent)

---

## 3. Service Specifications

### 3.1 Customer Service

**Purpose**: Manage Stripe customer creation and synchronization.

**File**: `backend/app/services/customer_service.py`

#### Methods:

##### `create_stripe_customer(user_id: int) -> str`

**Description**: Create Stripe customer for PodForger user.

**Parameters**:
- `user_id` (int): PodForger user ID

**Returns**: `str` - Stripe customer ID

**Logic**:
1. Fetch user from database
2. Check if user already has Stripe customer ID
3. If exists, return existing ID
4. Create Stripe customer:
   ```python
   customer = stripe.Customer.create(
       email=user.email,
       name=f"{user.first_name} {user.last_name}",
       metadata={"podforger_user_id": str(user_id)}
   )
   ```
5. Update user record with `stripe_customer_id`
6. Return customer ID

**Errors**:
- `stripe.error.InvalidRequestError` → `CustomerCreationError`
- `stripe.error.APIConnectionError` → Retry 3 times with exponential backoff
- Database error → Rollback transaction

**Tests** (8 tests):
- `test_create_stripe_customer_new_user`
- `test_create_stripe_customer_existing_customer_id_returns_existing`
- `test_create_stripe_customer_stripe_api_error`
- `test_create_stripe_customer_retries_on_connection_error`
- `test_create_stripe_customer_updates_user_record`
- `test_create_stripe_customer_metadata_includes_user_id`
- `test_create_stripe_customer_invalid_email`
- `test_create_stripe_customer_database_error_rolls_back`

---

##### `get_or_create_customer(user_id: int) -> str`

**Description**: Idempotent customer retrieval/creation.

**Parameters**:
- `user_id` (int): PodForger user ID

**Returns**: `str` - Stripe customer ID

**Logic**:
1. Fetch user from database
2. If `user.stripe_customer_id` exists:
   - Verify customer still exists in Stripe (API call)
   - If exists, return ID
   - If deleted, create new customer
3. If no `stripe_customer_id`, call `create_stripe_customer()`

**Tests** (5 tests):
- `test_get_or_create_customer_existing_valid_customer`
- `test_get_or_create_customer_existing_deleted_in_stripe_creates_new`
- `test_get_or_create_customer_no_existing_creates_new`
- `test_get_or_create_customer_idempotent`
- `test_get_or_create_customer_concurrent_calls`

---

##### `update_stripe_customer(user_id: int, email: str = None, name: str = None) -> None`

**Description**: Sync user profile changes to Stripe customer.

**Parameters**:
- `user_id` (int): PodForger user ID
- `email` (str, optional): New email
- `name` (str, optional): New name

**Logic**:
1. Get Stripe customer ID via `get_or_create_customer()`
2. Build update dict with non-None parameters
3. Call `stripe.Customer.modify(customer_id, **update_dict)`
4. Log sync success

**Tests** (4 tests):
- `test_update_stripe_customer_email_only`
- `test_update_stripe_customer_name_only`
- `test_update_stripe_customer_both_email_and_name`
- `test_update_stripe_customer_no_changes_no_api_call`

---

### 3.2 Payment Method Service

**Purpose**: Manage payment methods (credit cards) for users.

**File**: `backend/app/services/payment_method_service.py`

#### Methods:

##### `add_payment_method(user_id: int, stripe_payment_method_id: str) -> PaymentMethod`

**Description**: Attach payment method to customer and save to database.

**Parameters**:
- `user_id` (int): PodForger user ID
- `stripe_payment_method_id` (str): Stripe PaymentMethod ID (from frontend)

**Returns**: `PaymentMethod` model instance

**Logic**:
1. Get Stripe customer ID via `customer_service.get_or_create_customer()`
2. Attach payment method to customer:
   ```python
   payment_method = stripe.PaymentMethod.attach(
       stripe_payment_method_id,
       customer=stripe_customer_id
   )
   ```
3. Retrieve payment method details (brand, last4, exp_month, exp_year)
4. Create PaymentMethod record in database:
   ```python
   pm = PaymentMethod(
       user_id=user_id,
       stripe_payment_method_id=stripe_payment_method_id,
       type="card",
       card_brand=payment_method.card.brand,
       card_last4=payment_method.card.last4,
       card_exp_month=payment_method.card.exp_month,
       card_exp_year=payment_method.card.exp_year,
       is_default=False  # Not default initially
   )
   ```
5. Save to database
6. Return PaymentMethod instance

**Tests** (10 tests):
- `test_add_payment_method_success`
- `test_add_payment_method_attaches_to_customer`
- `test_add_payment_method_stores_card_details`
- `test_add_payment_method_duplicate_stripe_pm_id_raises_error`
- `test_add_payment_method_invalid_payment_method_id`
- `test_add_payment_method_creates_customer_if_not_exists`
- `test_add_payment_method_first_card_not_auto_default`
- `test_add_payment_method_stripe_api_error`
- `test_add_payment_method_database_error_detaches_from_stripe`
- `test_add_payment_method_non_card_type`

---

##### `set_default_payment_method(user_id: int, payment_method_id: int) -> None`

**Description**: Set payment method as default for user.

**Parameters**:
- `user_id` (int): PodForger user ID
- `payment_method_id` (int): PaymentMethod primary key

**Logic**:
1. Fetch PaymentMethod from database (verify belongs to user)
2. Set `is_default=False` for all user's other payment methods (transaction)
3. Set `is_default=True` for target payment method
4. Update Stripe customer default payment method:
   ```python
   stripe.Customer.modify(
       stripe_customer_id,
       invoice_settings={"default_payment_method": stripe_payment_method_id}
   )
   ```
5. Commit transaction

**Tests** (7 tests):
- `test_set_default_payment_method_success`
- `test_set_default_payment_method_clears_previous_default`
- `test_set_default_payment_method_updates_stripe_customer`
- `test_set_default_payment_method_wrong_user_raises_error`
- `test_set_default_payment_method_not_found_raises_error`
- `test_set_default_payment_method_stripe_api_error_rolls_back`
- `test_set_default_payment_method_transaction_rollback_on_error`

---

##### `remove_payment_method(payment_method_id: int) -> None`

**Description**: Detach payment method from Stripe and delete from database.

**Parameters**:
- `payment_method_id` (int): PaymentMethod primary key

**Logic**:
1. Fetch PaymentMethod from database
2. Check if payment method is default:
   - If default and user has other payment methods, raise error ("Cannot remove default payment method")
   - If default and only payment method, allow (will set no default)
3. Detach from Stripe:
   ```python
   stripe.PaymentMethod.detach(stripe_payment_method_id)
   ```
4. Delete from database
5. Commit transaction

**Tests** (8 tests):
- `test_remove_payment_method_success`
- `test_remove_payment_method_detaches_from_stripe`
- `test_remove_payment_method_deletes_from_database`
- `test_remove_payment_method_default_with_others_raises_error`
- `test_remove_payment_method_default_only_one_allowed`
- `test_remove_payment_method_not_found_raises_error`
- `test_remove_payment_method_stripe_api_error`
- `test_remove_payment_method_already_detached_in_stripe_continues`

---

##### `list_payment_methods(user_id: int) -> List[PaymentMethod]`

**Description**: Retrieve all payment methods for user.

**Parameters**:
- `user_id` (int): PodForger user ID

**Returns**: List of PaymentMethod instances, default first

**Logic**:
1. Query database:
   ```python
   payment_methods = db.query(PaymentMethod).filter(
       PaymentMethod.user_id == user_id
   ).order_by(
       PaymentMethod.is_default.desc(),  # Default first
       PaymentMethod.created_at.desc()
   ).all()
   ```
2. Return list

**Tests** (4 tests):
- `test_list_payment_methods_returns_all_for_user`
- `test_list_payment_methods_default_first`
- `test_list_payment_methods_empty_list_if_none`
- `test_list_payment_methods_does_not_return_other_users_cards`

---

### 3.3 Subscription Service

**Purpose**: Manage subscription lifecycle (create, upgrade, downgrade, cancel, reactivate).

**File**: `backend/app/services/subscription_service.py`

#### Methods:

##### `create_subscription(user_id: int, plan_id: int, payment_method_id: int = None, trial_days: int = 0) -> Subscription`

**Description**: Create new subscription for user.

**Parameters**:
- `user_id` (int): PodForger user ID
- `plan_id` (int): SubscriptionPlan ID
- `payment_method_id` (int, optional): PaymentMethod ID (required for paid plans)
- `trial_days` (int, default=0): Trial period in days

**Returns**: Subscription model instance

**Logic**:
1. Fetch SubscriptionPlan from database
2. Validate: User doesn't have active subscription already
3. If free plan:
   - Create Subscription record (no Stripe subscription)
   - Set status='active', no Stripe IDs
   - Return subscription
4. If paid plan:
   - Validate payment_method_id provided
   - Get Stripe customer ID via `customer_service.get_or_create_customer()`
   - Get Stripe payment method ID from database
   - Create Stripe subscription:
     ```python
     stripe_sub = stripe.Subscription.create(
         customer=stripe_customer_id,
         items=[{"price": plan.stripe_price_id_monthly}],
         default_payment_method=stripe_payment_method_id,
         trial_period_days=trial_days if trial_days > 0 else None,
         metadata={"podforger_user_id": str(user_id)}
     )
     ```
   - Create Subscription database record:
     ```python
     subscription = Subscription(
         user_id=user_id,
         plan_id=plan_id,
         stripe_subscription_id=stripe_sub.id,
         stripe_customer_id=stripe_customer_id,
         status=stripe_sub.status,  # "active" or "trialing"
         billing_cycle="monthly",
         current_period_start=datetime.fromtimestamp(stripe_sub.current_period_start),
         current_period_end=datetime.fromtimestamp(stripe_sub.current_period_end),
         trial_end=datetime.fromtimestamp(stripe_sub.trial_end) if stripe_sub.trial_end else None
     )
     ```
   - Save to database
   - Return subscription

**Tests** (15 tests):
- `test_create_subscription_free_plan`
- `test_create_subscription_paid_plan_with_payment_method`
- `test_create_subscription_creates_stripe_customer_if_not_exists`
- `test_create_subscription_with_trial_period`
- `test_create_subscription_paid_plan_without_payment_method_raises_error`
- `test_create_subscription_user_already_has_active_subscription_raises_error`
- `test_create_subscription_plan_not_found_raises_error`
- `test_create_subscription_stripe_api_error`
- `test_create_subscription_database_error_cancels_stripe_subscription`
- `test_create_subscription_sets_correct_billing_cycle`
- `test_create_subscription_syncs_period_dates_from_stripe`
- `test_create_subscription_free_plan_no_stripe_ids`
- `test_create_subscription_metadata_includes_user_id`
- `test_create_subscription_annual_billing_cycle`
- `test_create_subscription_inactive_plan_raises_error`

---

##### `get_user_subscription(user_id: int) -> Optional[Subscription]`

**Description**: Get active subscription for user.

**Parameters**:
- `user_id` (int): PodForger user ID

**Returns**: Subscription instance or None

**Logic**:
1. Query database:
   ```python
   subscription = db.query(Subscription).filter(
       Subscription.user_id == user_id,
       Subscription.status.in_(["active", "trialing", "past_due"])
   ).first()
   ```
2. Return subscription (or None if not found)

**Tests** (5 tests):
- `test_get_user_subscription_returns_active`
- `test_get_user_subscription_returns_trialing`
- `test_get_user_subscription_returns_past_due`
- `test_get_user_subscription_ignores_canceled`
- `test_get_user_subscription_returns_none_if_no_active`

---

##### `upgrade_subscription(subscription_id: int, new_plan_id: int) -> Subscription`

**Description**: Upgrade subscription to higher tier (immediate).

**Parameters**:
- `subscription_id` (int): Current subscription ID
- `new_plan_id` (int): New SubscriptionPlan ID

**Returns**: Updated Subscription instance

**Logic**:
1. Fetch Subscription and new SubscriptionPlan from database
2. Validate: New plan price >= current plan price (is upgrade)
3. If free plan → paid plan:
   - Validate user has default payment method
   - Create Stripe subscription (similar to create_subscription)
   - Update database record with Stripe IDs
4. If paid plan → paid plan:
   - Get new plan's Stripe Price ID
   - Update Stripe subscription:
     ```python
     stripe_sub = stripe.Subscription.modify(
         subscription.stripe_subscription_id,
         items=[{
             "id": stripe_sub.items.data[0].id,
             "price": new_plan.stripe_price_id_monthly
         }],
         proration_behavior="always_invoice"  # Immediate charge for difference
     )
     ```
   - Update database:
     ```python
     subscription.plan_id = new_plan_id
     subscription.status = stripe_sub.status
     ```
5. Save to database
6. Return updated subscription

**Tests** (12 tests):
- `test_upgrade_subscription_paid_to_higher_paid`
- `test_upgrade_subscription_free_to_paid`
- `test_upgrade_subscription_prorates_immediately`
- `test_upgrade_subscription_updates_database`
- `test_upgrade_subscription_downgrade_rejected`
- `test_upgrade_subscription_same_plan_rejected`
- `test_upgrade_subscription_free_to_paid_without_payment_method_raises_error`
- `test_upgrade_subscription_invalid_plan_id`
- `test_upgrade_subscription_stripe_api_error`
- `test_upgrade_subscription_updates_period_dates`
- `test_upgrade_subscription_creates_invoice`
- `test_upgrade_subscription_annual_to_annual_different_tier`

---

##### `downgrade_subscription(subscription_id: int, new_plan_id: int) -> Subscription`

**Description**: Downgrade subscription to lower tier (at period end).

**Parameters**:
- `subscription_id` (int): Current subscription ID
- `new_plan_id` (int): New SubscriptionPlan ID

**Returns**: Updated Subscription instance

**Logic**:
1. Fetch Subscription and new SubscriptionPlan
2. Validate: New plan price < current plan price (is downgrade)
3. Schedule downgrade at period end:
   ```python
   stripe_sub = stripe.Subscription.modify(
       subscription.stripe_subscription_id,
       items=[{
           "id": stripe_sub.items.data[0].id,
           "price": new_plan.stripe_price_id_monthly
       }],
       proration_behavior="none",  # No immediate charge
       billing_cycle_anchor="unchanged"  # Change at period end
   )
   ```
4. Update database:
   ```python
   subscription.metadata = {
       **subscription.metadata,
       "scheduled_plan_change": {
           "new_plan_id": new_plan_id,
           "effective_date": subscription.current_period_end.isoformat()
       }
   }
   ```
5. Save to database
6. Return subscription

**Tests** (8 tests):
- `test_downgrade_subscription_paid_to_lower_paid`
- `test_downgrade_subscription_paid_to_free`
- `test_downgrade_subscription_scheduled_at_period_end`
- `test_downgrade_subscription_no_immediate_proration`
- `test_downgrade_subscription_upgrade_rejected`
- `test_downgrade_subscription_metadata_updated`
- `test_downgrade_subscription_stripe_api_error`
- `test_downgrade_subscription_webhook_applies_change`

---

##### `cancel_subscription(subscription_id: int, cancel_immediately: bool = False) -> Subscription`

**Description**: Cancel subscription (immediate or at period end).

**Parameters**:
- `subscription_id` (int): Subscription ID
- `cancel_immediately` (bool, default=False): Cancel now vs at period end

**Returns**: Updated Subscription instance

**Logic**:
1. Fetch Subscription from database
2. If free plan:
   - Set status='canceled', canceled_at=now()
   - Save to database
3. If paid plan:
   - If immediate:
     ```python
     stripe_sub = stripe.Subscription.cancel(subscription.stripe_subscription_id)
     subscription.status = "canceled"
     subscription.canceled_at = datetime.now()
     subscription.current_period_end = datetime.now()
     ```
   - If at period end:
     ```python
     stripe_sub = stripe.Subscription.modify(
         subscription.stripe_subscription_id,
         cancel_at_period_end=True
     )
     subscription.cancel_at_period_end = True
     ```
4. Save to database
5. Return subscription

**Tests** (10 tests):
- `test_cancel_subscription_immediately_paid_plan`
- `test_cancel_subscription_at_period_end_paid_plan`
- `test_cancel_subscription_free_plan`
- `test_cancel_subscription_sets_canceled_at`
- `test_cancel_subscription_updates_stripe`
- `test_cancel_subscription_updates_database`
- `test_cancel_subscription_already_canceled_idempotent`
- `test_cancel_subscription_stripe_api_error`
- `test_cancel_subscription_at_period_end_keeps_access`
- `test_cancel_subscription_immediate_loses_access`

---

##### `reactivate_subscription(subscription_id: int) -> Subscription`

**Description**: Reactivate canceled subscription (before period ends).

**Parameters**:
- `subscription_id` (int): Subscription ID

**Returns**: Reactivated Subscription instance

**Logic**:
1. Fetch Subscription
2. Validate: Subscription is canceled but period not ended yet
3. Reactivate in Stripe:
   ```python
   stripe_sub = stripe.Subscription.modify(
       subscription.stripe_subscription_id,
       cancel_at_period_end=False
   )
   ```
4. Update database:
   ```python
   subscription.cancel_at_period_end = False
   subscription.canceled_at = None
   ```
5. Save to database
6. Return subscription

**Tests** (6 tests):
- `test_reactivate_subscription_success`
- `test_reactivate_subscription_before_period_end`
- `test_reactivate_subscription_after_period_end_fails`
- `test_reactivate_subscription_not_canceled_fails`
- `test_reactivate_subscription_updates_stripe`
- `test_reactivate_subscription_stripe_api_error`

---

##### `sync_subscription_from_stripe(stripe_subscription_id: str) -> Subscription`

**Description**: Sync subscription status from Stripe (called by webhooks).

**Parameters**:
- `stripe_subscription_id` (str): Stripe Subscription ID

**Returns**: Updated Subscription instance

**Logic**:
1. Fetch subscription from Stripe API
2. Find matching Subscription in database
3. Update all fields from Stripe data:
   ```python
   subscription.status = stripe_sub.status
   subscription.current_period_start = datetime.fromtimestamp(stripe_sub.current_period_start)
   subscription.current_period_end = datetime.fromtimestamp(stripe_sub.current_period_end)
   subscription.cancel_at_period_end = stripe_sub.cancel_at_period_end
   # ... etc
   ```
4. Save to database
5. Return subscription

**Tests** (7 tests):
- `test_sync_subscription_from_stripe_updates_status`
- `test_sync_subscription_from_stripe_updates_period_dates`
- `test_sync_subscription_from_stripe_updates_trial_end`
- `test_sync_subscription_from_stripe_not_found_in_database_creates_new`
- `test_sync_subscription_from_stripe_deleted_in_stripe_marks_canceled`
- `test_sync_subscription_from_stripe_metadata_synced`
- `test_sync_subscription_from_stripe_handles_missing_fields`

---

### 3.4 Invoice Service

**Purpose**: Sync and retrieve invoice data from Stripe.

**File**: `backend/app/services/invoice_service.py`

#### Methods:

##### `list_invoices(user_id: int, limit: int = 10, starting_after: str = None) -> List[Invoice]`

**Description**: List invoices for user (paginated).

**Parameters**:
- `user_id` (int): PodForger user ID
- `limit` (int, default=10): Results per page
- `starting_after` (str, optional): Stripe invoice ID for pagination

**Returns**: List of Invoice instances

**Logic**:
1. Get user's subscription
2. Query database:
   ```python
   invoices = db.query(Invoice).join(Subscription).filter(
       Subscription.user_id == user_id
   ).order_by(
       Invoice.created_at.desc()
   ).limit(limit).all()
   ```
3. Return invoices

**Tests** (6 tests):
- `test_list_invoices_returns_user_invoices_only`
- `test_list_invoices_ordered_by_date_descending`
- `test_list_invoices_limit_respected`
- `test_list_invoices_pagination_with_starting_after`
- `test_list_invoices_empty_list_if_no_invoices`
- `test_list_invoices_includes_draft_and_paid`

---

##### `get_invoice(invoice_id: int) -> Invoice`

**Description**: Get single invoice by ID.

**Parameters**:
- `invoice_id` (int): Invoice primary key

**Returns**: Invoice instance

**Logic**:
1. Query database: `db.query(Invoice).get(invoice_id)`
2. If not found, raise `InvoiceNotFoundError`
3. Return invoice

**Tests** (3 tests):
- `test_get_invoice_success`
- `test_get_invoice_not_found_raises_error`
- `test_get_invoice_returns_all_fields`

---

##### `sync_invoice_from_stripe(stripe_invoice_id: str) -> Invoice`

**Description**: Sync invoice from Stripe (called by webhooks).

**Parameters**:
- `stripe_invoice_id` (str): Stripe Invoice ID

**Returns**: Invoice instance (created or updated)

**Logic**:
1. Fetch invoice from Stripe API
2. Find subscription by `stripe_subscription_id`
3. Check if invoice exists in database:
   ```python
   invoice = db.query(Invoice).filter(
       Invoice.stripe_invoice_id == stripe_invoice_id
   ).first()
   ```
4. If exists, update fields
5. If not exists, create new:
   ```python
   invoice = Invoice(
       subscription_id=subscription.subscription_id,
       stripe_invoice_id=stripe_invoice.id,
       invoice_number=stripe_invoice.number,
       amount_due=stripe_invoice.amount_due,
       amount_paid=stripe_invoice.amount_paid,
       currency=stripe_invoice.currency,
       status=stripe_invoice.status,
       hosted_invoice_url=stripe_invoice.hosted_invoice_url,
       invoice_pdf=stripe_invoice.invoice_pdf,
       period_start=datetime.fromtimestamp(stripe_invoice.period_start),
       period_end=datetime.fromtimestamp(stripe_invoice.period_end),
       paid_at=datetime.fromtimestamp(stripe_invoice.status_transitions.paid_at) if stripe_invoice.status == "paid" else None
   )
   ```
6. Save to database
7. Return invoice

**Tests** (8 tests):
- `test_sync_invoice_from_stripe_creates_new`
- `test_sync_invoice_from_stripe_updates_existing`
- `test_sync_invoice_from_stripe_syncs_all_fields`
- `test_sync_invoice_from_stripe_paid_status_sets_paid_at`
- `test_sync_invoice_from_stripe_subscription_not_found_raises_error`
- `test_sync_invoice_from_stripe_idempotent`
- `test_sync_invoice_from_stripe_handles_missing_optional_fields`
- `test_sync_invoice_from_stripe_deleted_invoice_marks_void`

---

### 3.5 Usage Tracking Service

**Purpose**: Track resource usage and enforce quotas.

**File**: `backend/app/services/usage_tracking_service.py`

#### Methods:

##### `record_episode_generation(user_id: int, episode_id: int, duration_minutes: int) -> UsageRecord`

**Description**: Record episode generation usage.

**Parameters**:
- `user_id` (int): User ID
- `episode_id` (int): Episode ID
- `duration_minutes` (int): Audio duration in minutes

**Returns**: UsageRecord instance

**Logic**:
1. Get user's active subscription
2. Create usage record:
   ```python
   usage = UsageRecord(
       subscription_id=subscription.subscription_id,
       user_id=user_id,
       resource_type="episode_generated",
       quantity=1,
       metadata={"episode_id": episode_id}
   )
   ```
3. Create audio minutes usage record:
   ```python
   minutes_usage = UsageRecord(
       subscription_id=subscription.subscription_id,
       user_id=user_id,
       resource_type="audio_minutes",
       quantity=duration_minutes,
       metadata={"episode_id": episode_id}
   )
   ```
4. Save both to database
5. Return episode usage record

**Tests** (8 tests):
- `test_record_episode_generation_creates_episode_usage`
- `test_record_episode_generation_creates_minutes_usage`
- `test_record_episode_generation_links_to_subscription`
- `test_record_episode_generation_stores_episode_id_in_metadata`
- `test_record_episode_generation_no_subscription_raises_error`
- `test_record_episode_generation_zero_minutes_allowed`
- `test_record_episode_generation_negative_minutes_raises_error`
- `test_record_episode_generation_database_error_rolls_back`

---

##### `record_podcast_creation(user_id: int, podcast_id: int) -> UsageRecord`

**Description**: Record podcast creation usage.

**Parameters**:
- `user_id` (int): User ID
- `podcast_id` (int): Podcast ID

**Returns**: UsageRecord instance

**Logic**:
1. Get user's active subscription
2. Create usage record:
   ```python
   usage = UsageRecord(
       subscription_id=subscription.subscription_id,
       user_id=user_id,
       resource_type="podcast_created",
       quantity=1,
       metadata={"podcast_id": podcast_id}
   )
   ```
3. Save to database
4. Return usage record

**Tests** (5 tests):
- `test_record_podcast_creation_creates_usage`
- `test_record_podcast_creation_links_to_subscription`
- `test_record_podcast_creation_stores_podcast_id`
- `test_record_podcast_creation_no_subscription_uses_free_plan`
- `test_record_podcast_creation_metadata_includes_timestamp`

---

##### `get_usage_summary(user_id: int, start_date: datetime = None, end_date: datetime = None) -> dict`

**Description**: Get usage summary for user in date range.

**Parameters**:
- `user_id` (int): User ID
- `start_date` (datetime, optional): Start of period (default: current period start)
- `end_date` (datetime, optional): End of period (default: now)

**Returns**: Dict with usage statistics

**Logic**:
1. Get user's active subscription
2. If no dates provided, use subscription's current_period_start and now
3. Query usage records:
   ```python
   podcasts_created = db.query(func.sum(UsageRecord.quantity)).filter(
       UsageRecord.user_id == user_id,
       UsageRecord.resource_type == "podcast_created",
       UsageRecord.timestamp >= start_date,
       UsageRecord.timestamp <= end_date
   ).scalar() or 0

   episodes_generated = db.query(func.sum(UsageRecord.quantity)).filter(
       UsageRecord.user_id == user_id,
       UsageRecord.resource_type == "episode_generated",
       UsageRecord.timestamp >= start_date,
       UsageRecord.timestamp <= end_date
   ).scalar() or 0

   audio_minutes = db.query(func.sum(UsageRecord.quantity)).filter(
       UsageRecord.user_id == user_id,
       UsageRecord.resource_type == "audio_minutes",
       UsageRecord.timestamp >= start_date,
       UsageRecord.timestamp <= end_date
   ).scalar() or 0
   ```
4. Return summary:
   ```python
   return {
       "podcasts_created": podcasts_created,
       "episodes_generated": episodes_generated,
       "audio_minutes": audio_minutes,
       "period_start": start_date,
       "period_end": end_date
   }
   ```

**Tests** (10 tests):
- `test_get_usage_summary_returns_all_types`
- `test_get_usage_summary_filters_by_date_range`
- `test_get_usage_summary_defaults_to_current_period`
- `test_get_usage_summary_zero_if_no_usage`
- `test_get_usage_summary_sums_quantities_correctly`
- `test_get_usage_summary_excludes_other_users`
- `test_get_usage_summary_custom_date_range`
- `test_get_usage_summary_includes_period_dates_in_response`
- `test_get_usage_summary_no_subscription_returns_zero`
- `test_get_usage_summary_handles_timezone_correctly`

---

##### `check_quota_exceeded(user_id: int, resource_type: str) -> bool`

**Description**: Check if user has exceeded quota for resource type.

**Parameters**:
- `user_id` (int): User ID
- `resource_type` (str): "podcast_created" or "episode_generated" or "audio_minutes"

**Returns**: `True` if quota exceeded, `False` otherwise

**Logic**:
1. Get user's active subscription
2. Get subscription plan
3. Get usage summary for current period
4. Check quota based on resource_type:
   ```python
   if resource_type == "podcast_created":
       if plan.max_podcasts is None:  # Unlimited
           return False
       total_podcasts = db.query(func.count(Podcast.podcast_id)).filter(
           Podcast.user_id == user_id
       ).scalar()
       return total_podcasts >= plan.max_podcasts

   elif resource_type == "episode_generated":
       if plan.max_episodes_per_month is None:
           return False
       return usage["episodes_generated"] >= plan.max_episodes_per_month

   elif resource_type == "audio_minutes":
       if plan.max_minutes_per_month is None:
           return False
       return usage["audio_minutes"] >= plan.max_minutes_per_month
   ```
5. Return boolean

**Tests** (12 tests):
- `test_check_quota_exceeded_podcast_under_limit`
- `test_check_quota_exceeded_podcast_at_limit`
- `test_check_quota_exceeded_podcast_over_limit`
- `test_check_quota_exceeded_episode_under_limit`
- `test_check_quota_exceeded_episode_at_limit`
- `test_check_quota_exceeded_episode_over_limit`
- `test_check_quota_exceeded_minutes_under_limit`
- `test_check_quota_exceeded_minutes_over_limit`
- `test_check_quota_exceeded_unlimited_plan_always_false`
- `test_check_quota_exceeded_free_plan_limits_enforced`
- `test_check_quota_exceeded_no_subscription_uses_free_limits`
- `test_check_quota_exceeded_invalid_resource_type_raises_error`

---

##### `sync_usage_to_stripe(user_id: int) -> None`

**Description**: Report metered usage to Stripe (for usage-based billing - future).

**Parameters**:
- `user_id` (int): User ID

**Logic**:
1. Get unsynced usage records for user
2. For each record:
   - Report to Stripe (if subscription uses metered billing)
   - Mark as synced_to_stripe=True, synced_at=now()
3. Save to database

**Tests** (5 tests):
- `test_sync_usage_to_stripe_marks_synced`
- `test_sync_usage_to_stripe_only_syncs_unsynced`
- `test_sync_usage_to_stripe_non_metered_plan_skips`
- `test_sync_usage_to_stripe_stripe_api_error`
- `test_sync_usage_to_stripe_idempotent`

---

### 3.6 Webhook Handler Service

**Purpose**: Process Stripe webhook events and route to appropriate services.

**File**: `backend/app/services/webhook_handler_service.py`

#### Methods:

##### `verify_webhook_signature(payload: bytes, signature: str) -> bool`

**Description**: Verify Stripe webhook signature for security.

**Parameters**:
- `payload` (bytes): Raw webhook request body
- `signature` (str): Stripe-Signature header value

**Returns**: `True` if valid, raises error if invalid

**Logic**:
1. Use Stripe SDK to verify:
   ```python
   try:
       event = stripe.Webhook.construct_event(
           payload, signature, settings.STRIPE_WEBHOOK_SECRET
       )
       return True
   except stripe.error.SignatureVerificationError:
       raise WebhookSignatureError("Invalid webhook signature")
   ```

**Tests** (4 tests):
- `test_verify_webhook_signature_valid`
- `test_verify_webhook_signature_invalid_raises_error`
- `test_verify_webhook_signature_wrong_secret_raises_error`
- `test_verify_webhook_signature_tampered_payload_raises_error`

---

##### `handle_webhook_event(event: dict) -> None`

**Description**: Route webhook event to appropriate handler.

**Parameters**:
- `event` (dict): Stripe Event object (after signature verification)

**Logic**:
1. Log webhook event to database:
   ```python
   webhook_event = StripeWebhookEvent(
       stripe_event_id=event["id"],
       event_type=event["type"],
       api_version=event["api_version"],
       data=event["data"],
       processed=False
   )
   db.add(webhook_event)
   db.commit()
   ```
2. Route to handler based on event type:
   ```python
   handlers = {
       "customer.subscription.created": handle_customer_subscription_created,
       "customer.subscription.updated": handle_customer_subscription_updated,
       "customer.subscription.deleted": handle_customer_subscription_deleted,
       "customer.subscription.trial_will_end": handle_customer_subscription_trial_will_end,
       "invoice.paid": handle_invoice_paid,
       "invoice.payment_failed": handle_invoice_payment_failed,
       "invoice.finalized": handle_invoice_finalized,
       "payment_method.attached": handle_payment_method_attached,
       "payment_method.detached": handle_payment_method_detached,
       "checkout.session.completed": handle_checkout_session_completed,
       # ... more handlers
   }

   handler = handlers.get(event["type"])
   if handler:
       handler(event)
   else:
       logger.warning(f"No handler for event type: {event['type']}")
   ```
3. Mark event as processed:
   ```python
   webhook_event.processed = True
   webhook_event.processed_at = datetime.now()
   db.commit()
   ```
4. Handle errors:
   ```python
   except Exception as e:
       webhook_event.error_message = str(e)
       webhook_event.retry_count += 1
       if webhook_event.retry_count < 3:
           # Schedule retry
           pass
       db.commit()
       raise
   ```

**Tests** (10 tests):
- `test_handle_webhook_event_logs_to_database`
- `test_handle_webhook_event_routes_to_correct_handler`
- `test_handle_webhook_event_marks_processed`
- `test_handle_webhook_event_unknown_type_logs_warning`
- `test_handle_webhook_event_handler_error_increments_retry`
- `test_handle_webhook_event_max_retries_no_retry`
- `test_handle_webhook_event_duplicate_event_id_skips`
- `test_handle_webhook_event_stores_api_version`
- `test_handle_webhook_event_stores_full_data_payload`
- `test_handle_webhook_event_transaction_rollback_on_error`

---

##### Individual Event Handlers (16 handlers)

**1. `handle_customer_subscription_created(event: dict)`**

Logic: Call `subscription_service.sync_subscription_from_stripe()`

**2. `handle_customer_subscription_updated(event: dict)`**

Logic: Call `subscription_service.sync_subscription_from_stripe()`

**3. `handle_customer_subscription_deleted(event: dict)`**

Logic:
- Sync subscription from Stripe
- Set status to "canceled"
- Set canceled_at to now

**4. `handle_customer_subscription_trial_will_end(event: dict)`**

Logic:
- Send email notification to user (future: Part 5)
- Log trial ending soon

**5. `handle_invoice_paid(event: dict)`**

Logic:
- Call `invoice_service.sync_invoice_from_stripe()`
- Send receipt email to user (future)

**6. `handle_invoice_payment_failed(event: dict)`**

Logic:
- Sync invoice
- Send payment failed email to user
- Update subscription status to "past_due"

**7. `handle_invoice_finalized(event: dict)`**

Logic:
- Sync invoice from Stripe

**8. `handle_payment_method_attached(event: dict)`**

Logic:
- Log payment method attached
- Optionally sync to database

**9. `handle_payment_method_detached(event: dict)`**

Logic:
- Find PaymentMethod in database
- Delete record

**10. `handle_checkout_session_completed(event: dict)`**

Logic:
- Get checkout session data
- Create subscription if mode == "subscription"
- Process one-time payment if mode == "payment"

**11-16. Additional handlers for edge cases**

**Tests for handlers** (30+ tests total):
- 2-3 tests per handler
- Test happy path
- Test error handling
- Test idempotency

---

## 4. Error Handling

### 4.1 Custom Exceptions

**File**: `backend/app/services/exceptions.py`

```python
class StripeServiceError(Exception):
    """Base exception for Stripe service errors."""
    pass

class CustomerCreationError(StripeServiceError):
    """Failed to create Stripe customer."""
    pass

class PaymentMethodError(StripeServiceError):
    """Payment method operation failed."""
    pass

class SubscriptionError(StripeServiceError):
    """Subscription operation failed."""
    pass

class QuotaExceededError(StripeServiceError):
    """User has exceeded quota."""
    def __init__(self, resource_type: str, limit: int):
        self.resource_type = resource_type
        self.limit = limit
        super().__init__(f"Quota exceeded for {resource_type}. Limit: {limit}")

class WebhookSignatureError(StripeServiceError):
    """Webhook signature verification failed."""
    pass

class InvoiceNotFoundError(StripeServiceError):
    """Invoice not found."""
    pass
```

### 4.2 Stripe API Error Translation

**Function**: `translate_stripe_error(stripe_error: stripe.error.StripeError) -> str`

```python
def translate_stripe_error(error: stripe.error.StripeError) -> str:
    """Translate Stripe API error to user-friendly message."""
    error_messages = {
        "card_declined": "Your card was declined. Please try a different card.",
        "expired_card": "Your card has expired. Please update your payment method.",
        "insufficient_funds": "Insufficient funds. Please use a different payment method.",
        "incorrect_cvc": "Incorrect CVC. Please check your card details.",
        "processing_error": "Payment processing error. Please try again.",
        "rate_limit": "Too many requests. Please try again in a moment.",
        # ... more mappings
    }

    if isinstance(error, stripe.error.CardError):
        code = error.error.code
        return error_messages.get(code, f"Payment error: {error.user_message}")

    elif isinstance(error, stripe.error.RateLimitError):
        return error_messages["rate_limit"]

    elif isinstance(error, stripe.error.InvalidRequestError):
        return "Invalid request. Please contact support."

    elif isinstance(error, stripe.error.AuthenticationError):
        return "Authentication error. Please contact support."

    elif isinstance(error, stripe.error.APIConnectionError):
        return "Connection error. Please try again."

    else:
        return "An unexpected error occurred. Please contact support."
```

**Tests** (8 tests):
- `test_translate_stripe_error_card_declined`
- `test_translate_stripe_error_expired_card`
- `test_translate_stripe_error_rate_limit`
- `test_translate_stripe_error_invalid_request`
- `test_translate_stripe_error_authentication`
- `test_translate_stripe_error_connection`
- `test_translate_stripe_error_unknown_code_uses_fallback`
- `test_translate_stripe_error_includes_user_message_if_available`

---

## 5. Test Requirements

### 5.1 Test Coverage Target

**Target**: 85%+ test coverage for all services.

### 5.2 Unit Tests Summary

**Total Test Files**: 7

1. `tests/unit/services/test_customer_service.py` (17 tests)
2. `tests/unit/services/test_payment_method_service.py` (29 tests)
3. `tests/unit/services/test_subscription_service.py` (58 tests)
4. `tests/unit/services/test_invoice_service.py` (17 tests)
5. `tests/unit/services/test_usage_tracking_service.py` (40 tests)
6. `tests/unit/services/test_webhook_handler_service.py` (44 tests)
7. `tests/unit/services/test_exceptions.py` (8 tests)

**Total Unit Tests**: 213+

### 5.3 Integration Tests

**File**: `tests/integration/test_stripe_services_integration.py`

**Purpose**: Test services with real Stripe Test Mode API calls.

**Test Cases** (15 tests):
- `test_end_to_end_subscription_lifecycle`
- `test_create_customer_and_add_payment_method`
- `test_create_subscription_with_trial`
- `test_upgrade_subscription_prorates_correctly`
- `test_downgrade_subscription_scheduled_at_period_end`
- `test_cancel_and_reactivate_subscription`
- `test_webhook_sync_subscription_status`
- `test_invoice_sync_from_stripe`
- `test_usage_tracking_and_quota_enforcement`
- `test_payment_method_set_default`
- `test_remove_payment_method_detaches_from_stripe`
- `test_customer_deleted_in_stripe_handled`
- `test_subscription_trial_ending_webhook`
- `test_invoice_payment_failed_webhook`
- `test_concurrent_subscription_operations`

**Requirements**:
- Use Stripe test mode API keys
- Use Stripe test cards (4242424242424242, etc.)
- Clean up test data after each test

---

## 6. Observability

### 6.1 Structured Logging

**All services use structlog**:

```python
import structlog

logger = structlog.get_logger(__name__)

# Example usage in service
logger.info(
    "subscription_created",
    user_id=user_id,
    plan_id=plan_id,
    stripe_subscription_id=stripe_sub.id,
    trial_days=trial_days
)

logger.error(
    "stripe_api_error",
    error_type=type(e).__name__,
    error_message=str(e),
    user_id=user_id,
    operation="create_subscription"
)
```

### 6.2 Metrics (Prometheus)

**Track key metrics**:

```python
from prometheus_client import Counter, Histogram

# Counters
stripe_api_calls = Counter("stripe_api_calls_total", "Total Stripe API calls", ["method", "status"])
subscription_created = Counter("subscription_created_total", "Subscriptions created", ["plan_name"])
quota_exceeded = Counter("quota_exceeded_total", "Quota exceeded events", ["resource_type"])

# Histograms
stripe_api_latency = Histogram("stripe_api_latency_seconds", "Stripe API call latency", ["method"])

# Usage
with stripe_api_latency.labels(method="create_subscription").time():
    stripe_sub = stripe.Subscription.create(...)
stripe_api_calls.labels(method="create_subscription", status="success").inc()
```

---

## 7. Security Considerations

### 7.1 Webhook Security

✅ **Signature verification MANDATORY**:
- Every webhook call must verify Stripe signature
- Reject unsigned/invalid webhooks
- Log all webhook verification failures

✅ **Idempotency**:
- Check `stripe_event_id` for duplicates before processing
- Skip already-processed events
- Prevent double-charging or duplicate operations

### 7.2 Payment Method Security

✅ **PCI Compliance**:
- Never store full card numbers
- Only store last4, brand, exp_month, exp_year (safe tokenized data)
- All card data captured via Stripe.js (frontend → Stripe, never touches backend)

✅ **Customer validation**:
- Always verify payment method belongs to user before operations
- Prevent user A from removing user B's payment method

### 7.3 Subscription Security

✅ **User isolation**:
- All operations check `user_id` matches subscription owner
- Prevent cross-user subscription manipulation

✅ **Plan validation**:
- Verify plan is active before creating subscription
- Validate plan price for upgrades/downgrades

---

## 8. Performance Considerations

### 8.1 Database Optimization

✅ **Eager loading**:
```python
subscription = db.query(Subscription).options(
    joinedload(Subscription.plan),
    joinedload(Subscription.user)
).filter(Subscription.subscription_id == subscription_id).first()
```

✅ **Query optimization**:
- Use indexes on foreign keys (already in Part 1)
- Use `func.count()` for quota checks (faster than fetching all rows)

### 8.2 Stripe API Optimization

✅ **Minimize API calls**:
- Cache Stripe customer IDs in database
- Only sync from Stripe when necessary
- Use webhooks instead of polling

✅ **Batch operations** (future):
- Batch invoice retrieval
- Batch usage reporting

---

## 9. Rollback Plan

### 9.1 Service Rollback

**No database changes** in Part 2 (all models in Part 1).

**Rollback procedure**:
1. Stop API server
2. Remove service files
3. Restart API server with Part 1 only

**Impact**: No data loss (database unchanged).

---

## 10. Acceptance Criteria

**Definition of Done for Part 2**:

✅ All 6 service files implemented
✅ All service methods complete (no stubs, no TODOs)
✅ 213+ unit tests passing (100% pass rate)
✅ 15+ integration tests passing (with Stripe Test Mode)
✅ Test coverage >= 85%
✅ Error handling comprehensive (custom exceptions + Stripe error translation)
✅ Structured logging in all services
✅ All service methods have Google-style docstrings
✅ Zero linting errors (`ruff check`)
✅ Zero type errors (`mypy`)
✅ Code review PASSED (zero CRITICAL/HIGH issues)
✅ Implementation report created

---

## 11. Dependencies

### 11.1 Python Packages (from Part 1)

- `stripe==8.0.0` (already added in Part 1)
- `structlog` (for logging)
- `prometheus-client` (for metrics)

### 11.2 Existing Dependencies

- Part 1 models (Subscription, SubscriptionPlan, PaymentMethod, Invoice, UsageRecord, StripeWebhookEvent, User)
- Part 1 Stripe client (`app.core.stripe_client`)
- Part 1 configuration (`app.core.config`)

---

## 12. Future Enhancements (Out of Scope)

- **Email notifications** (trial ending, payment failed, receipt) → Future
- **Metered billing** (usage-based pricing) → Future
- **Multi-currency support** → Future
- **Dunning management** (retry failed payments) → Future
- **Customer portal session** (managed by Stripe) → Part 3
- **Discount codes / coupons** → Future

---

**Document Version**: 1.0
**Last Updated**: 2025-11-09
**Next Review**: After Part 2 implementation complete
**Owner**: Development Team
**Status**: Ready for Implementation
