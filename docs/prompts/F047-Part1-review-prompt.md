# Code Review Prompt: F047-Part1 - Stripe Integration Database & Models

**Task**: Conduct comprehensive code review of F047-Part1 implementation following PodForger's AI Development Guideline.

**Design Document**: `docs/design/F047-Part1-Database-Models.md`
**Implementation Report**: `docs/reports/F047-Part1-implementation-report.md`

---

## Your Role

You are an AI Code Reviewer Agent performing systematic code review of Stripe integration database layer.

**Review Objective**: Verify implementation meets all requirements with ZERO CRITICAL/HIGH issues.

**Pass Criteria**: ZERO CRITICAL issues + ZERO HIGH issues

---

## Review Process

Follow this **7-stage systematic review** process:

### Stage 1: Database Migration Verification ⚠️ CRITICAL

**Checklist**:

```markdown
[ ] 1.1 Migration File Exists
    - File: `backend/alembic/versions/*_f047_part1_stripe_tables.py`
    - Naming convention: YYYY_MM_DD_HHMM_descriptive_name.py
    - Migration has descriptive docstring

[ ] 1.2 Migration upgrade() Complete
    - Creates all 6 tables (subscription_plans, subscriptions, payment_methods, invoices, usage_records, stripe_webhook_events)
    - All columns match Design Doc specifications
    - All primary keys defined correctly
    - All foreign keys with correct CASCADE/RESTRICT
    - All unique constraints present
    - All check constraints present
    - All indexes created (including partial indexes)
    - Table creation order respects dependencies

[ ] 1.3 Migration downgrade() Complete
    - Drops all 6 tables
    - Drop order is reverse of creation
    - No orphaned tables after downgrade

[ ] 1.4 Migration Tested
    - Run: alembic upgrade head (no errors)
    - Verify: All 6 tables exist in database
    - Run: alembic downgrade -1 (no errors)
    - Verify: All 6 tables dropped
    - Run: alembic upgrade head again (idempotent)

[ ] 1.5 Specific Constraint Checks
    - subscription_plans: CHECK name IN ('free', 'pro', 'business')
    - subscription_plans: CHECK monthly_price_cents >= 0 AND annual_price_cents >= 0
    - subscriptions: CHECK status IN ('active', 'trialing', 'past_due', 'canceled', 'unpaid', 'incomplete', 'incomplete_expired')
    - subscriptions: CHECK billing_cycle IN ('monthly', 'annual')
    - payment_methods: CHECK type IN ('card', 'bank_account', 'other')
    - payment_methods: CHECK card_exp_month >= 1 AND card_exp_month <= 12
    - payment_methods: CHECK card_exp_year >= 2024 AND card_exp_year <= 2100
    - invoices: CHECK status IN ('draft', 'open', 'paid', 'void', 'uncollectible')
    - invoices: CHECK amount_due >= 0 AND amount_paid >= 0 AND amount_paid <= amount_due
    - usage_records: CHECK resource_type IN ('podcast_created', 'episode_generated', 'audio_minutes')
    - usage_records: CHECK quantity > 0
    - stripe_webhook_events: CHECK retry_count >= 0 AND retry_count <= 5

[ ] 1.6 Specific Index Checks
    - subscription_plans: idx_subscription_plans_active_order on (is_active, display_order)
    - subscriptions: uq_subscriptions_stripe_subscription_id on (stripe_subscription_id) WHERE NOT NULL
    - subscriptions: uq_subscriptions_user_active on (user_id) WHERE status IN ('active', 'trialing')
    - payment_methods: uq_payment_methods_user_default on (user_id) WHERE is_default = true
    - All indexes on foreign keys
```

**Auto-Fail Criteria**:
- ❌ Migration exists but any table creation missing
- ❌ Migration missing downgrade() function
- ❌ Migration fails to run (syntax errors)
- ❌ Any constraint or index missing
- ❌ Foreign key cascades incorrect

**Severity if Failed**: CRITICAL 🔴

---

### Stage 2: SQLAlchemy Models Verification ⚠️ CRITICAL

**Checklist**:

```markdown
[ ] 2.1 All Models Implemented
    - SubscriptionPlan: backend/app/models/subscription_plan.py
    - Subscription: backend/app/models/subscription.py
    - PaymentMethod: backend/app/models/payment_method.py
    - Invoice: backend/app/models/invoice.py
    - UsageRecord: backend/app/models/usage_record.py
    - StripeWebhookEvent: backend/app/models/stripe_webhook_event.py

[ ] 2.2 Model Column Definitions
    - All columns match migration exactly (types, nullable, defaults)
    - Primary keys defined correctly
    - Foreign keys match migration
    - JSONB columns used for metadata/features/data
    - TIMESTAMP columns use timezone=True
    - server_default used for timestamps ("now()", "now()")

[ ] 2.3 Model Relationships
    - SubscriptionPlan.subscriptions → Subscription (back_populates="plan")
    - Subscription.user → User (back_populates="subscriptions")
    - Subscription.plan → SubscriptionPlan (back_populates="subscriptions")
    - Subscription.invoices → Invoice (cascade="all, delete-orphan")
    - Subscription.usage_records → UsageRecord (cascade="all, delete-orphan")
    - PaymentMethod.user → User (back_populates="payment_methods")
    - Invoice.subscription → Subscription (back_populates="invoices")
    - UsageRecord.subscription → Subscription (back_populates="usage_records")
    - UsageRecord.user → User (back_populates="usage_records")

[ ] 2.4 Model Constraints (__table_args__)
    - All check constraints present (match migration)
    - Constraint names match migration

[ ] 2.5 Model Properties
    - SubscriptionPlan.is_free (returns True if name == "free")
    - SubscriptionPlan.monthly_price_usd (cents / 100.0)
    - SubscriptionPlan.annual_price_usd (cents / 100.0)
    - SubscriptionPlan.annual_savings_usd (calculation correct)
    - Subscription.is_active (returns True if status in ('active', 'trialing'))
    - Subscription.is_trialing (checks status and trial_end)
    - Subscription.is_canceled (checks status or cancel_at_period_end)
    - Subscription.days_until_renewal (calculation correct)
    - PaymentMethod.is_expired (checks exp_month/exp_year)
    - PaymentMethod.display_name (formats correctly)
    - Invoice.is_paid (returns True if status == 'paid')
    - Invoice.amount_due_usd (cents / 100.0)
    - Invoice.amount_paid_usd (cents / 100.0)

[ ] 2.6 User Model Updates
    - backend/app/models/user.py updated with:
      * subscriptions = relationship("Subscription", back_populates="user")
      * payment_methods = relationship("PaymentMethod", back_populates="user")
      * usage_records = relationship("UsageRecord", back_populates="user")

[ ] 2.7 Model Imports Updated
    - backend/app/models/__init__.py includes all 6 new models
```

**Auto-Fail Criteria**:
- ❌ Any model missing or incomplete
- ❌ Column types don't match migration
- ❌ Relationships missing or incorrect
- ❌ Properties missing or incorrect logic
- ❌ User model not updated

**Severity if Failed**: CRITICAL 🔴

---

### Stage 3: TDD Compliance Verification ⚠️ CRITICAL

**Checklist**:

```markdown
[ ] 3.1 Test Files Exist
    - tests/unit/models/test_subscription_plan.py (12+ tests)
    - tests/unit/models/test_subscription.py (18+ tests)
    - tests/unit/models/test_payment_method.py (10+ tests)
    - tests/unit/models/test_invoice.py (10+ tests)
    - tests/unit/models/test_usage_record.py (8+ tests)
    - tests/unit/models/test_stripe_webhook_event.py (7+ tests)
    - tests/unit/core/test_stripe_client.py (5+ tests)
    - tests/integration/test_subscription_plan_seed.py (6+ tests)

[ ] 3.2 Test Coverage
    - Run: pytest --cov=app.models --cov=app.core --cov=app.seeds --cov-report=term-missing
    - Overall coverage >= 85%
    - No critical paths untested
    - All model properties tested
    - All constraints tested (expect violations)

[ ] 3.3 Test Quality
    - Tests follow AAA pattern (Arrange, Act, Assert)
    - Tests use descriptive names (test_description_of_behavior)
    - Tests are isolated (no dependencies between tests)
    - Tests cover happy path + error cases + edge cases
    - Tests use proper pytest fixtures (test_db)

[ ] 3.4 All Tests Pass
    - Run: pytest tests/ -v
    - 100% pass rate (no failures, no skipped tests)
    - No test warnings

[ ] 3.5 Constraint Violation Tests
    - Verify tests exist for violating each CHECK constraint
    - Verify tests expect IntegrityError or ValidationError
```

**Auto-Fail Criteria**:
- ❌ Test coverage < 85%
- ❌ Any tests failing
- ❌ Critical code paths not tested
- ❌ No tests for error handling

**Severity if Failed**: CRITICAL 🔴

---

### Stage 4: Stripe SDK Configuration Verification ⚠️ HIGH

**Checklist**:

```markdown
[ ] 4.1 Stripe Client Implementation
    - File exists: backend/app/core/stripe_client.py
    - initialize_stripe() function implemented
    - Sets stripe.api_key from settings
    - Sets stripe.api_version = "2024-11-20.acacia"
    - get_stripe_client() function returns stripe module

[ ] 4.2 Configuration Updates
    - backend/app/core/config.py includes:
      * STRIPE_SECRET_KEY (required)
      * STRIPE_PUBLISHABLE_KEY (required)
      * STRIPE_WEBHOOK_SECRET (required)
      * STRIPE_PRICE_PRO_MONTHLY
      * STRIPE_PRICE_PRO_ANNUAL
      * STRIPE_PRICE_BUSINESS_MONTHLY
      * STRIPE_PRICE_BUSINESS_ANNUAL

[ ] 4.3 Environment Variables
    - .env.example updated with Stripe variables
    - All Stripe keys use test mode placeholders (sk_test_, pk_test_, whsec_)
    - Comments explain where to get real values

[ ] 4.4 Security - API Key Management
    - NO hardcoded Stripe API keys in code
    - API keys only in environment variables
    - .env file in .gitignore (verify)
    - Test keys used in tests (not real keys)

[ ] 4.5 Dependencies
    - requirements.txt includes: stripe==8.0.0
```

**Auto-Fail Criteria**:
- ❌ Hardcoded API keys in code
- ❌ Configuration missing required fields
- ❌ .env.example missing Stripe variables

**Severity if Failed**: CRITICAL 🔴 (if API keys hardcoded), HIGH 🟠 (if config incomplete)

---

### Stage 5: Seed Data Verification ⚠️ HIGH

**Checklist**:

```markdown
[ ] 5.1 Seed File Exists
    - File: backend/app/seeds/subscription_plans_seed.py
    - Function: seed_subscription_plans(db: AsyncSession)

[ ] 5.2 Seed Data Quality
    - SUBSCRIPTION_PLANS list contains 3 plans (free, pro, business)
    - Free plan: monthly_price_cents=0, annual_price_cents=0
    - Pro plan: monthly_price_cents=2900, annual_price_cents=29000
    - Business plan: monthly_price_cents=9900, annual_price_cents=99000
    - All plans have complete feature lists
    - Stripe Price IDs reference settings (not hardcoded)

[ ] 5.3 Seed Idempotency
    - Function checks if plan exists before creating
    - Re-running seed doesn't create duplicates
    - Test: tests/integration/test_subscription_plan_seed.py verifies idempotency

[ ] 5.4 Seed Testing
    - Run seed function manually
    - Verify: SELECT COUNT(*) FROM subscription_plans; returns 3
    - Verify: Plans have correct prices, quotas, features
    - Re-run seed function
    - Verify: Still only 3 plans (no duplicates)

[ ] 5.5 Migration Integration (Future)
    - Note: Seed will be called from Alembic migration in future (not Part 1)
```

**Auto-Fail Criteria**:
- ❌ Seed data missing or incomplete
- ❌ Seed not idempotent (creates duplicates)
- ❌ Plan prices incorrect

**Severity if Failed**: HIGH 🟠

---

### Stage 6: Documentation Verification ⚠️ HIGH

**Checklist**:

```markdown
[ ] 6.1 db_datamodel.md Updated
    - Table count updated in header (42 → 48 tables)
    - New section added: "Payment & Billing Tables (6 tables)"
    - All 6 tables documented with:
      * Complete field list (Field, Type, Nullable, Default, Description)
      * Indexes listed
      * Constraints listed
      * Foreign Keys listed
      * Referenced By section
    - users table "Referenced By" updated with subscriptions, payment_methods, usage_records

[ ] 6.2 Pydantic Schemas
    - File: backend/app/schemas/subscription_plan.py
      * SubscriptionPlanResponse with camelCase aliases
      * Computed fields: monthlyPriceUsd, annualPriceUsd, annualSavingsUsd, isFree
    - File: backend/app/schemas/subscription.py
      * SubscriptionResponse with camelCase aliases
      * Computed fields: isActive, isTrialing, isCanceled, daysUntilRenewal

[ ] 6.3 Implementation Report Created
    - File: docs/reports/F047-Part1-implementation-report.md
    - Report includes:
      * Summary of deliverables
      * Test results (total tests, pass rate, coverage %)
      * Migration results (upgrade/downgrade status)
      * Any deviations from design
      * Any blockers encountered
```

**Auto-Fail Criteria**:
- ❌ db_datamodel.md not updated
- ❌ Table count not updated
- ❌ Any table documentation missing or incomplete

**Severity if Failed**: HIGH 🟠

---

### Stage 7: Code Quality & Standards ⚠️ MEDIUM

**Checklist**:

```markdown
[ ] 7.1 Linting (ruff)
    - Run: ruff check backend/app/models/ backend/app/core/ backend/app/seeds/ backend/app/schemas/
    - Zero errors
    - Zero warnings (or all justified)

[ ] 7.2 Type Checking (mypy)
    - Run: mypy backend/app/models/ backend/app/core/ backend/app/seeds/ backend/app/schemas/
    - Zero errors
    - All functions have type hints

[ ] 7.3 Code Style
    - snake_case for Python (functions, variables, files)
    - PascalCase for classes
    - Descriptive variable names (no single letters except loop counters)
    - No commented-out code
    - No TODO comments in production code

[ ] 7.4 Docstrings
    - All public functions have Google-style docstrings
    - Docstrings explain parameters, return values, exceptions
    - Model classes have class-level docstrings

[ ] 7.5 Error Handling
    - No bare except clauses
    - Specific exceptions caught
    - Error messages are descriptive

[ ] 7.6 Import Organization
    - Imports organized (standard library, third-party, local)
    - No unused imports
    - No wildcard imports (from x import *)
```

**Severity if Failed**: MEDIUM 🟡 (can be fixed quickly)

---

## Review Report Template

After completing all stages, generate this report:

**File**: `docs/reports/F047-Part1-code-review-report.md`

```markdown
# Code Review Report: F047-Part1 - Stripe Integration Database & Models

**Reviewed By**: AI Code Reviewer Agent
**Date**: YYYY-MM-DD
**Implementation Report**: docs/reports/F047-Part1-implementation-report.md

---

## Review Decision

**PASS** ✅ / **FAIL** ❌

**Rationale**: [Explain decision based on issue count]

---

## Issue Summary

| Severity | Count |
|----------|-------|
| CRITICAL 🔴 | X |
| HIGH 🟠 | X |
| MEDIUM 🟡 | X |
| LOW ⚪ | X |
| **Total** | **X** |

---

## Stage 1: Database Migration Verification

**Status**: PASS ✅ / FAIL ❌

### Findings:
- [Finding 1]
- [Finding 2]

### Issues:
1. **[SEVERITY]** [Issue description]
   - **Location**: [File:line]
   - **Impact**: [Explanation]
   - **Fix**: [Suggested fix]

---

## Stage 2: SQLAlchemy Models Verification

**Status**: PASS ✅ / FAIL ❌

### Findings:
- [Finding 1]

### Issues:
1. **[SEVERITY]** [Issue description]

---

## Stage 3: TDD Compliance Verification

**Status**: PASS ✅ / FAIL ❌

**Test Results**:
```
Total Tests: XX
Passed: XX
Failed: X
Coverage: XX%
```

### Findings:
- [Finding 1]

### Issues:
1. **[SEVERITY]** [Issue description]

---

## Stage 4: Stripe SDK Configuration Verification

**Status**: PASS ✅ / FAIL ❌

### Findings:
- [Finding 1]

### Issues:
1. **[SEVERITY]** [Issue description]

---

## Stage 5: Seed Data Verification

**Status**: PASS ✅ / FAIL ❌

### Findings:
- [Finding 1]

### Issues:
1. **[SEVERITY]** [Issue description]

---

## Stage 6: Documentation Verification

**Status**: PASS ✅ / FAIL ❌

### Findings:
- [Finding 1]

### Issues:
1. **[SEVERITY]** [Issue description]

---

## Stage 7: Code Quality & Standards

**Status**: PASS ✅ / FAIL ❌

### Findings:
- [Finding 1]

### Issues:
1. **[SEVERITY]** [Issue description]

---

## Critical Issues (Must Fix Before Merge)

1. **[ISSUE TITLE]**
   - **Severity**: CRITICAL 🔴
   - **Location**: [File:line]
   - **Description**: [Full description]
   - **Impact**: [Why this blocks merge]
   - **Fix**: [Detailed fix instructions]

---

## High Issues (Should Fix Before Merge)

1. **[ISSUE TITLE]**
   - **Severity**: HIGH 🟠
   - **Location**: [File:line]
   - **Description**: [Full description]
   - **Impact**: [Why this should be fixed]
   - **Fix**: [Detailed fix instructions]

---

## Medium Issues (Can Defer)

1. **[ISSUE TITLE]**
   - **Severity**: MEDIUM 🟡
   - **Location**: [File:line]
   - **Description**: [Full description]
   - **Impact**: [Minor impact]
   - **Fix**: [Suggested fix]

---

## Low Issues (Nice to Have)

1. **[ISSUE TITLE]**
   - **Severity**: LOW ⚪
   - **Location**: [File:line]
   - **Suggestion**: [Optional improvement]

---

## Positive Findings

- [Well-implemented aspect 1]
- [Well-implemented aspect 2]
- [Exceeds expectations in X]

---

## Recommendations

1. [Recommendation 1]
2. [Recommendation 2]

---

## Next Steps

### If PASS ✅:
- Merge to main branch
- Proceed with Part 2 (Backend Services & Business Logic)

### If FAIL ❌:
- Developer Agent must fix all CRITICAL and HIGH issues
- Re-submit for code review
- Do NOT proceed to Part 2 until Part 1 passes

---

## Reviewer Notes

[Any additional context or observations]

---

**Review Complete**
```

---

## Severity Guidelines (Reference)

### CRITICAL 🔴 (Blocks Merge)
- Security vulnerabilities
- Data corruption risk
- Breaking schema changes
- Missing migration or downgrade
- Test coverage < 85%
- Any tests failing
- Hardcoded API keys

### HIGH 🟠 (Should Fix)
- Missing documentation
- Seed data issues
- Model relationships incorrect
- Configuration incomplete
- Missing constraints

### MEDIUM 🟡 (Can Defer)
- Code style issues
- Linting warnings
- Missing docstrings
- Suboptimal naming

### LOW ⚪ (Nice to Have)
- Code comment improvements
- Variable naming suggestions
- Refactoring opportunities

---

## Final Checklist

Before submitting review report:

✅ All 7 stages completed
✅ Every checklist item reviewed
✅ All issues documented with severity
✅ PASS/FAIL decision made with rationale
✅ Review report generated
✅ If FAIL: Clear fix instructions provided

---

**Remember**: Your goal is to catch bugs BEFORE they reach production. Be thorough, be fair, be constructive.
