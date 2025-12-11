# F089 - Unified Pricing & Upgrade Flow

**Feature ID**: F089
**Version**: 1.0
**Last Updated**: 2025-12-11
**Status**: Design
**Author**: AI Designer Agent
**Reviewer**: Sergio Gaspar
**Workflow**: Workflow A - Full Pipeline (API changes involved)

---

## AI Development Strategy References

This document follows the **AI Development Strategy** (docs/AI_DEVELOPMENT_STRATEGY.md):
- **Workflow Type**: Workflow A - Full Pipeline (API endpoint additions)
- **Agent Responsible**: Design Architect Agent (Phase 1)
- **Contract-First Development**: OpenAPI contracts defined in this document
- **Expected Outputs**:
  - This design document
  - OpenAPI contracts for new endpoints
  - Updated seed data for annual plan
  - Updated `docs/api-design.md`

**Reference Documents**:
- Master Strategy: `docs/AI_DEVELOPMENT_STRATEGY.md`
- Workflow A Specification: `docs/workflows/WORKFLOW_A_FULL_PIPELINE.md`
- Related Feature: `docs/design/DD-F082-Annual-Subscriptions.md`

---

## Table of Contents

1. [Overview](#1-overview)
2. [Database Changes](#2-database-changes)
3. [API Changes](#3-api-changes)
4. [Seed Data / Configuration](#4-seed-data--configuration)
5. [Test Requirements](#5-test-requirements)
6. [Security Considerations](#6-security-considerations)
7. [Performance Requirements](#7-performance-requirements)
8. [Implementation Details](#8-implementation-details)
9. [Rollback Plan](#9-rollback-plan)
10. [Acceptance Criteria](#10-acceptance-criteria)
11. [Definition of Done](#11-definition-of-done)

---

## 1. Overview

### Feature Summary

F089 consolidates all upgrade paths in PodForger into a single, unified `/dashboard/upgrade` page. Currently, the application has 6+ different upgrade flows with inconsistent routing, circular redirects, and an incomplete annual billing implementation (F082). This feature:

1. Creates a new `/dashboard/upgrade` page as the single destination for all logged-in upgrade flows
2. Implements Stripe Checkout for subscription purchases (consistent with minute packages)
3. Completes the F082 annual billing toggle across all pricing displays
4. Fixes authentication state bugs on the public `/pricing` page
5. Handles plan switching (monthly↔annual) with immediate proration
6. Provides a clean downgrade path via subscription cancellation

### Feature ID
- **ID**: F089
- **Phase**: Phase 5 (Polish)
- **Priority**: HIGH
- **Effort Estimate**: Medium (3-4 days)

### Dependencies
- **Depends On**:
  - F047: Stripe Integration - Core payment infrastructure
  - F048: Tier Management - tier_configurations table
  - F082: Annual Subscriptions - plan_group_id column (partially implemented)
- **Blocks**: None

### Affected Modules
- [x] Backend (Python/FastAPI)
- [x] Frontend (Next.js/React)
- [ ] Database (PostgreSQL) - Seed data only, no schema changes
- [ ] TTS Service
- [ ] Task Queue / Worker
- [ ] Documentation Only

### Related Documents
- **Functional Requirements**: `docs/design/DD-F082-Annual-Subscriptions.md`
- **API Design**: `docs/api-design.md` (sections to update)
- **Database Schema**: `docs/db_datamodel.md` (no changes needed)

---

## 2. Database Changes

### Schema Changes Required
- [ ] **YES** - Database schema will be modified
- [x] **NO** - No database changes (seed data only)

**Note**: F082 already added `plan_group_id` column to `subscription_plans`. This feature only adds seed data for the annual plan variant.

---

## 3. API Changes

### API Changes Required
- [x] **YES** - API endpoints will be added/modified (complete sections below)
- [ ] **NO** - No API changes

---

### 3.1 Endpoints Added/Modified

#### Endpoint 1: Create Subscription Checkout Session

| Attribute | Value |
|-----------|-------|
| **Method** | POST |
| **Backend URL** | `/api/v1/billing/subscriptions/checkout` |
| **Frontend URL** | `/api/v1/billing/subscriptions/checkout` |
| **Authentication** | Required |
| **Authorization** | Any Authenticated User |

**Request Schema**:
```json
{
  "plan_id": 2,
  "billing_interval": "month",
  "success_url": "https://app.podforger.com/dashboard/settings/billing?success=true",
  "cancel_url": "https://app.podforger.com/dashboard/upgrade?cancelled=true"
}
```

**Response Schema (Success - 201 Created)**:
```json
{
  "checkout_url": "https://checkout.stripe.com/pay/cs_test_xxx",
  "session_id": "cs_test_xxx"
}
```

**Response Schema (Error)**:
```json
{
  "detail": "Already subscribed to this tier"
}
```

**Status Codes**:
- `201 Created` - Checkout session created successfully
- `400 Bad Request` - Invalid plan_id or billing_interval
- `401 Unauthorized` - Not authenticated
- `409 Conflict` - Already subscribed to this tier

**Business Logic**:
1. Validate user is authenticated
2. Get plan by plan_id, verify it exists and is active
3. Check billing_interval matches plan's billing_interval OR find annual/monthly variant
4. Verify user is not already on this tier (prevent duplicate subscriptions)
5. Get or create Stripe customer for user
6. Create Stripe Checkout Session in `subscription` mode
7. Return checkout URL for frontend redirect

---

#### Endpoint 2: Get Upgrade-Eligible Plans

| Attribute | Value |
|-----------|-------|
| **Method** | GET |
| **Backend URL** | `/api/v1/pricing/upgrade-options` |
| **Frontend URL** | `/api/v1/pricing/upgrade-options` |
| **Authentication** | Required |
| **Authorization** | Any Authenticated User |

**Request Schema**: None (GET with no body)

**Response Schema (Success - 200 OK)**:
```json
{
  "current_tier": "free",
  "current_sort_order": 1,
  "eligible_plans": [
    {
      "tier_name": "pro",
      "display_name": "Pro Tier",
      "description": "Unlock the full potential...",
      "monthly_minutes_quota": 240,
      "max_podcasts": null,
      "max_episode_duration_minutes": 60,
      "retention_days": 365,
      "features": {
        "can_publish_publicly": true,
        "has_analytics": true,
        "has_youtube_integration": false,
        "has_rss_feeds": true
      },
      "pricing": {
        "price_cents": 1000,
        "currency": "USD",
        "billing_interval": "month",
        "stripe_price_id": "price_xxx",
        "plan_id": 2
      },
      "annual_pricing": {
        "price_cents": 10000,
        "currency": "USD",
        "billing_interval": "year",
        "monthly_cost_cents": 833,
        "savings_percent": 17,
        "savings_cents": 2000,
        "stripe_price_id": "price_yyy",
        "plan_id": 3
      },
      "is_highlighted": true,
      "cta_text": "Upgrade Now",
      "sort_order": 2
    }
  ]
}
```

**Status Codes**:
- `200 OK` - Success
- `401 Unauthorized` - Not authenticated

**Business Logic**:
1. Get user's current subscription and tier
2. Get current tier's sort_order from tier_configurations
3. Query all active tiers where sort_order > current tier's sort_order
4. For each tier, include both monthly and annual pricing if available
5. Return filtered list of upgrade-eligible plans

---

#### Endpoint 3: Switch Billing Interval (Existing - Enhanced)

| Attribute | Value |
|-----------|-------|
| **Method** | POST |
| **Backend URL** | `/api/v1/billing/subscriptions/switch-interval` |
| **Frontend URL** | `/api/v1/billing/subscriptions/switch-interval` |
| **Authentication** | Required |
| **Authorization** | Pro User or higher |

**Request Schema**:
```json
{
  "target_interval": "year"
}
```

**Response Schema (Success - 200 OK)**:
```json
{
  "success": true,
  "message": "Successfully switched to annual billing",
  "effective_date": "2025-12-11T10:00:00Z",
  "new_price_cents": 10000,
  "new_interval": "year",
  "proration_amount_cents": -500
}
```

**Status Codes**:
- `200 OK` - Successfully switched
- `400 Bad Request` - Invalid target_interval or already on that interval
- `401 Unauthorized` - Not authenticated
- `403 Forbidden` - Not on a paid tier (free users cannot switch)
- `404 Not Found` - No annual/monthly variant exists

**Business Logic**:
1. Verify user has active paid subscription
2. Find plan variant with same plan_group_id but different billing_interval
3. Call Stripe API to modify subscription with proration
4. Update database with new plan_id
5. Return success with proration details

---

### 3.2 Frontend/Backend URL Alignment Verification

**Verification Checklist**:
- [x] Backend URL matches frontend URL exactly
- [x] Path parameters consistent
- [x] Query parameters documented
- [x] Request/response schemas match on both sides

**URL Comparison Table**:
| Backend URL | Frontend URL | Match? |
|-------------|--------------|--------|
| /api/v1/billing/subscriptions/checkout | /api/v1/billing/subscriptions/checkout | ✅ |
| /api/v1/pricing/upgrade-options | /api/v1/pricing/upgrade-options | ✅ |
| /api/v1/billing/subscriptions/switch-interval | /api/v1/billing/subscriptions/switch-interval | ✅ |

---

### 3.3 docs/api-design.md Update

**Sections to Update**:
- [x] Endpoint list (add new endpoints)
- [x] Endpoint documentation (full details)
- [x] Request/response examples
- [x] Error response documentation
- [x] Authentication/authorization requirements

---

## 4. Seed Data / Configuration

### Seed Data Required
- [x] **YES** - Seed data needed (add annual plan variant)
- [ ] **NO** - No seed data required

---

### 4.1 Seed SQL File

#### File Details
- **File Name**: `007_subscription_tiers.sql` (update existing)
- **Location**: `database/seed/`

#### Seed SQL Content (additions)
```sql
-- F089: Add Pro Annual plan variant
-- Update Pro Monthly to include plan_group_id
UPDATE subscription_plans
SET plan_group_id = 1,
    updated_at = CURRENT_TIMESTAMP
WHERE name = 'pro';

-- Pro Annual Plan ($100/year = 17% savings vs $120/year for monthly)
INSERT INTO subscription_plans (
    name,
    display_name,
    description,
    price_cents,
    currency,
    billing_interval,
    monthly_minutes,
    stripe_price_id,
    stripe_product_id,
    is_active,
    plan_group_id,
    created_at,
    updated_at
) VALUES (
    'pro_annual',
    'Pro Tier (Annual)',
    'Save 17% with annual billing. 240 minutes of audio per month, unlimited podcasts, and all premium features.',
    10000,  -- $100/year ($8.33/month effective)
    'USD',
    'year',
    240,
    NULL,  -- Populate when Stripe product created
    NULL,
    true,
    1,  -- Same group as pro monthly
    CURRENT_TIMESTAMP,
    CURRENT_TIMESTAMP
) ON CONFLICT (name) DO UPDATE SET
    display_name = EXCLUDED.display_name,
    description = EXCLUDED.description,
    price_cents = EXCLUDED.price_cents,
    billing_interval = EXCLUDED.billing_interval,
    monthly_minutes = EXCLUDED.monthly_minutes,
    plan_group_id = EXCLUDED.plan_group_id,
    updated_at = CURRENT_TIMESTAMP;
```

#### Seed Data Testing
- [ ] Seed file is idempotent (uses ON CONFLICT)
- [ ] Seed file tested manually
- [ ] Pro monthly has plan_group_id = 1
- [ ] Pro annual has plan_group_id = 1
- [ ] Both plans link correctly via plan_group_id

---

## 5. Test Requirements

### Test Coverage Target
- **Minimum Coverage**: 85%
- **Target Coverage**: 90%+

---

### 5.1 Backend Unit Tests

**Test File**: `backend/tests/unit/services/test_subscription_service_f089.py`

**Test Cases Required**:

```python
class TestSubscriptionCheckout:
    """Tests for subscription checkout session creation (F089)"""

    async def test_create_checkout_session_success(self):
        """Test successful checkout session creation for free user upgrading to pro"""
        # Arrange: Free tier user, pro plan
        # Act: Create checkout session
        # Assert: Returns valid checkout URL and session ID

    async def test_create_checkout_session_already_pro(self):
        """Test error when user already on Pro tier tries to upgrade to Pro"""
        # Assert: Returns 409 Conflict

    async def test_create_checkout_session_invalid_plan(self):
        """Test error for non-existent plan ID"""
        # Assert: Returns 400 Bad Request

    async def test_create_checkout_session_annual_variant(self):
        """Test checkout for annual billing variant"""
        # Arrange: Request with billing_interval='year'
        # Assert: Creates session with annual price

class TestUpgradeEligibility:
    """Tests for upgrade eligibility filtering (F089)"""

    async def test_free_user_sees_pro_plans(self):
        """Free user should see Pro monthly and annual as upgrade options"""
        # Assert: eligible_plans contains pro tier

    async def test_pro_user_sees_no_upgrades(self):
        """Pro user should see empty eligible plans (no higher tiers)"""
        # Assert: eligible_plans is empty

    async def test_sort_order_filtering(self):
        """Plans with lower or equal sort_order are filtered out"""
        # Arrange: User on tier with sort_order=2
        # Assert: Only tiers with sort_order > 2 returned

class TestPlanSwitching:
    """Tests for monthly/annual plan switching (F089)"""

    async def test_switch_monthly_to_annual(self):
        """Test switching from monthly to annual billing"""
        # Assert: Stripe called with proration, DB updated

    async def test_switch_annual_to_monthly(self):
        """Test switching from annual to monthly billing"""
        # Assert: Stripe called, scheduled for end of period

    async def test_switch_free_user_forbidden(self):
        """Free users cannot switch intervals"""
        # Assert: Returns 403 Forbidden

    async def test_switch_already_on_interval(self):
        """Error when already on requested interval"""
        # Assert: Returns 400 Bad Request
```

---

### 5.2 Backend Integration Tests

**Test File**: `backend/tests/integration/api/test_upgrade_api_f089.py`

**Test Cases Required**:

```python
class TestSubscriptionCheckoutAPI:
    """Integration tests for subscription checkout endpoint (F089)"""

    async def test_checkout_endpoint_creates_stripe_session(self, client, auth_headers, mock_stripe):
        """POST /billing/subscriptions/checkout creates Stripe Checkout session"""
        response = await client.post(
            "/api/v1/billing/subscriptions/checkout",
            json={
                "plan_id": 2,
                "billing_interval": "month",
                "success_url": "http://localhost:3000/success",
                "cancel_url": "http://localhost:3000/cancel"
            },
            headers=auth_headers
        )
        assert response.status_code == 201
        assert "checkout_url" in response.json()

    async def test_checkout_requires_auth(self, client):
        """Endpoint requires authentication"""
        response = await client.post("/api/v1/billing/subscriptions/checkout", json={})
        assert response.status_code == 401

class TestUpgradeOptionsAPI:
    """Integration tests for upgrade options endpoint (F089)"""

    async def test_upgrade_options_filters_by_sort_order(self, client, free_user_headers):
        """GET /pricing/upgrade-options returns only upgrade paths"""
        response = await client.get(
            "/api/v1/pricing/upgrade-options",
            headers=free_user_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert data["current_tier"] == "free"
        assert len(data["eligible_plans"]) > 0
        for plan in data["eligible_plans"]:
            assert plan["sort_order"] > data["current_sort_order"]
```

---

### 5.3 Frontend Unit Tests

**Test File**: `frontend/tests/unit/components/upgrade/UpgradePlanCard.test.tsx`

```typescript
describe('UpgradePlanCard', () => {
  it('displays monthly price when monthly billing selected', () => {
    render(<UpgradePlanCard tier={mockProTier} billingInterval="month" onSelect={jest.fn()} />);
    expect(screen.getByText('$10')).toBeInTheDocument();
    expect(screen.getByText('/mo')).toBeInTheDocument();
  });

  it('displays effective monthly price when annual billing selected', () => {
    render(<UpgradePlanCard tier={mockProTier} billingInterval="year" onSelect={jest.fn()} />);
    expect(screen.getByText('$8.33')).toBeInTheDocument(); // $100/12
  });

  it('shows savings badge for annual plans', () => {
    render(<UpgradePlanCard tier={mockProTier} billingInterval="year" onSelect={jest.fn()} />);
    expect(screen.getByText(/save 17%/i)).toBeInTheDocument();
  });

  it('calls onSelect with plan ID when upgrade button clicked', () => {
    const onSelect = jest.fn();
    render(<UpgradePlanCard tier={mockProTier} billingInterval="month" onSelect={onSelect} />);
    fireEvent.click(screen.getByRole('button', { name: /upgrade/i }));
    expect(onSelect).toHaveBeenCalledWith(2); // pro plan_id
  });
});

describe('CurrentPlanBadge', () => {
  it('displays current tier name', () => {
    render(<CurrentPlanBadge tier={mockFreeTier} />);
    expect(screen.getByText('Free Tier')).toBeInTheDocument();
    expect(screen.getByText('Current')).toBeInTheDocument();
  });
});

describe('BillingIntervalToggle', () => {
  it('defaults to monthly when no default specified', () => {
    render(<BillingIntervalToggle onIntervalChange={jest.fn()} />);
    expect(screen.getByRole('button', { name: /monthly/i })).toHaveAttribute('data-state', 'on');
  });

  it('calls onIntervalChange when toggled', () => {
    const onChange = jest.fn();
    render(<BillingIntervalToggle onIntervalChange={onChange} />);
    fireEvent.click(screen.getByRole('button', { name: /annual/i }));
    expect(onChange).toHaveBeenCalledWith('year');
  });
});
```

---

### 5.4 E2E Tests

**Test File**: `frontend/tests/e2e/specs/upgrade-flow.spec.ts`

```typescript
import { test, expect } from '@playwright/test';

test.describe('Upgrade Flow (F089)', () => {
  test('free user can access upgrade page and see Pro tier', async ({ page }) => {
    // Login as free user
    await page.goto('/auth/signin');
    await page.fill('[name="email"]', 'sergio.gaspar@innovation-ways.com');
    await page.fill('[name="password"]', 'Jobe.4ever.123');
    await page.click('button[type="submit"]');

    // Navigate to upgrade page
    await page.goto('/dashboard/upgrade');

    // Verify Pro tier is shown
    await expect(page.getByText('Pro Tier')).toBeVisible();
    await expect(page.getByText('240 minutes')).toBeVisible();
    await expect(page.getByRole('button', { name: /upgrade/i })).toBeEnabled();
  });

  test('upgrade banner routes to /dashboard/upgrade', async ({ page }) => {
    await loginAsFreeUser(page);
    await page.goto('/dashboard');

    // Find and click upgrade banner
    const banner = page.locator('[data-testid="upgrade-banner"]');
    if (await banner.isVisible()) {
      await banner.getByRole('button', { name: /upgrade/i }).click();
      await expect(page).toHaveURL('/dashboard/upgrade');
    }
  });

  test('billing interval toggle updates displayed prices', async ({ page }) => {
    await loginAsFreeUser(page);
    await page.goto('/dashboard/upgrade');

    // Default should be monthly
    await expect(page.getByText('$10')).toBeVisible();

    // Switch to annual
    await page.click('[data-testid="billing-toggle-annual"]');

    // Should show effective monthly price with savings
    await expect(page.getByText('$8.33')).toBeVisible();
    await expect(page.getByText(/save 17%/i)).toBeVisible();
  });

  test('upgrade button redirects to Stripe Checkout', async ({ page }) => {
    await loginAsFreeUser(page);
    await page.goto('/dashboard/upgrade');

    // Click upgrade
    await page.click('button:has-text("Upgrade to Pro")');

    // Should redirect to Stripe (mock or verify URL pattern)
    await expect(page).toHaveURL(/checkout\.stripe\.com/);
  });

  test('public /pricing page shows correct auth state when logged in', async ({ page }) => {
    await loginAsFreeUser(page);
    await page.goto('/pricing');

    // Should NOT show "Log in" - should show user menu or avatar
    await expect(page.getByText('Log in')).not.toBeVisible();
    // Should show upgrade button that goes to /dashboard/upgrade
  });
});
```

---

## 6. Security Considerations

### Security Requirements
- [x] **Authentication Required**: Yes - All upgrade endpoints
- [x] **Authorization Required**: Any authenticated user for upgrade, Pro+ for switching
- [x] **Input Validation**: plan_id, billing_interval, URLs
- [x] **Output Sanitization**: N/A (no user-generated content)

---

### 6.1 Input Validation

**Fields to Validate**:
| Field | Validation Rules |
|-------|------------------|
| plan_id | Must be positive integer, must exist in subscription_plans |
| billing_interval | Must be "month" or "year" |
| success_url | Must be valid URL, must match allowed origins |
| cancel_url | Must be valid URL, must match allowed origins |

**Validation Implementation**:
```python
from pydantic import BaseModel, Field, field_validator, HttpUrl
from typing import Literal

class SubscriptionCheckoutRequest(BaseModel):
    """Request schema for subscription checkout (F089)"""
    plan_id: int = Field(..., gt=0, description="Plan ID to subscribe to")
    billing_interval: Literal["month", "year"] = Field(
        default="month",
        description="Billing interval"
    )
    success_url: HttpUrl = Field(..., description="URL after successful payment")
    cancel_url: HttpUrl = Field(..., description="URL if checkout cancelled")

    @field_validator('success_url', 'cancel_url')
    @classmethod
    def validate_allowed_origins(cls, v: HttpUrl) -> HttpUrl:
        allowed_origins = [
            "http://localhost:3000",
            "https://app.podforger.com",
            "https://podforger.com"
        ]
        url_str = str(v)
        if not any(url_str.startswith(origin) for origin in allowed_origins):
            raise ValueError(f"URL must be from allowed origin")
        return v
```

---

### 6.2 Security Checklist

- [x] **SQL Injection Prevention**: All queries use SQLAlchemy ORM
- [x] **XSS Prevention**: N/A (no HTML rendering of user input)
- [x] **CSRF Prevention**: NextAuth.js handles CSRF for authenticated requests
- [x] **Authentication**: JWT tokens validated via NextAuth.js middleware
- [x] **Authorization**: Tier checks before plan switching
- [x] **Secrets Management**: Stripe keys in environment variables
- [x] **Rate Limiting**: Standard API rate limits apply
- [x] **HTTPS Only**: All Stripe URLs use HTTPS

---

## 7. Performance Requirements

### Performance Targets

| Metric | Target | Measurement Method |
|--------|--------|-------------------|
| Checkout creation | < 2s | Stripe API call + DB |
| Upgrade options API | < 200ms | Cached tier data |
| Page load (upgrade) | < 1s | React Query cache |

---

### 7.1 Database Performance

**Query Optimization**:
- [x] Pricing data cached in PricingService (5-minute TTL)
- [x] Tier configurations indexed by tier_name and sort_order
- [x] subscription_plans indexed by name and plan_group_id

---

### 7.2 Caching Strategy

**Caching Needed**: [x] Yes

**Cache Implementation**:
| Data | Cache Type | TTL | Invalidation Strategy |
|------|------------|-----|----------------------|
| Pricing tiers | In-memory (PricingService) | 5 min | Manual invalidation |
| User tier data | React Query | 5 min | On subscription change |
| Upgrade options | React Query | 1 hour | On user tier change |

---

## 8. Implementation Details

### 8.1 Backend Implementation

**Files to Create/Modify**:

| File | Action | Description |
|------|--------|-------------|
| `backend/app/api/v1/billing.py` | Modify | Add checkout endpoint |
| `backend/app/api/v1/pricing.py` | Modify | Add upgrade-options endpoint |
| `backend/app/schemas/billing.py` | Modify | Add new request/response schemas |
| `backend/app/services/subscription_service.py` | Modify | Add checkout logic, enhance switching |
| `backend/app/services/stripe_service.py` | Verify | Ensure subscription checkout works |

---

#### SubscriptionCheckoutRequest Schema
```python
# backend/app/schemas/billing.py

class SubscriptionCheckoutRequest(BaseModel):
    """Request for subscription checkout session (F089)."""
    plan_id: int = Field(..., gt=0, description="Plan ID to subscribe to")
    billing_interval: Literal["month", "year"] = Field(
        default="month",
        description="Billing interval: 'month' or 'year'"
    )
    success_url: HttpUrl = Field(..., description="URL after successful payment")
    cancel_url: HttpUrl = Field(..., description="URL if checkout cancelled")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "plan_id": 2,
                "billing_interval": "month",
                "success_url": "https://app.podforger.com/dashboard/settings/billing?success=true",
                "cancel_url": "https://app.podforger.com/dashboard/upgrade?cancelled=true"
            }
        }
    )


class SubscriptionCheckoutResponse(BaseModel):
    """Response with Stripe Checkout URL (F089)."""
    checkout_url: str = Field(..., description="Stripe Checkout URL to redirect to")
    session_id: str = Field(..., description="Stripe Checkout Session ID")


class UpgradeEligiblePlansResponse(BaseModel):
    """Response with plans user can upgrade to (F089)."""
    current_tier: str = Field(..., description="User's current tier name")
    current_sort_order: int = Field(..., description="Current tier's sort order")
    eligible_plans: list[PricingTier] = Field(
        default_factory=list,
        description="Plans available for upgrade"
    )
```

---

#### Checkout Endpoint
```python
# backend/app/api/v1/billing.py

@router.post(
    "/subscriptions/checkout",
    response_model=SubscriptionCheckoutResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create subscription checkout session",
    description="Creates a Stripe Checkout session for subscription upgrade (F089)",
)
async def create_subscription_checkout(
    request: SubscriptionCheckoutRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SubscriptionCheckoutResponse:
    """
    Create Stripe Checkout session for subscription upgrade.

    F089: Uses Stripe Checkout (not Elements) for subscription purchases.
    Consistent with minute package checkout flow (F084).
    """
    subscription_service = SubscriptionService(db)
    stripe_service = StripeService()

    # Get the plan
    plan = await subscription_service.get_plan_by_id(request.plan_id)
    if not plan:
        raise HTTPException(status_code=400, detail="Invalid plan ID")

    # Get user's current tier
    user_tier = await subscription_service.get_user_tier(current_user.user_id)

    # Check if already on this tier
    tier_name = plan.name.replace("_monthly", "").replace("_annual", "")
    if user_tier and user_tier.lower() == tier_name.lower():
        raise HTTPException(
            status_code=409,
            detail=f"Already subscribed to {tier_name} tier"
        )

    # Get or create Stripe customer
    customer_id = await stripe_service.get_or_create_customer(
        user_id=current_user.user_id,
        email=current_user.email,
        name=f"{current_user.first_name} {current_user.last_name}"
    )

    # Create checkout session
    checkout_session = await stripe_service.create_checkout_session(
        customer_id=customer_id,
        line_items=[{
            "price": plan.stripe_price_id,
            "quantity": 1
        }],
        mode="subscription",
        success_url=str(request.success_url),
        cancel_url=str(request.cancel_url),
        metadata={
            "user_id": str(current_user.user_id),
            "plan_id": str(plan.plan_id),
            "feature": "F089"
        }
    )

    return SubscriptionCheckoutResponse(
        checkout_url=checkout_session.url,
        session_id=checkout_session.id
    )
```

---

#### Upgrade Options Endpoint
```python
# backend/app/api/v1/pricing.py

@router.get(
    "/upgrade-options",
    response_model=UpgradeEligiblePlansResponse,
    summary="Get upgrade-eligible plans",
    description="Returns plans user can upgrade to based on tier sort_order (F089)",
)
async def get_upgrade_options(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UpgradeEligiblePlansResponse:
    """
    Get plans user can upgrade to based on sort_order.

    F089: Returns only plans with higher sort_order than current tier.
    Filters out downgrades and current plan.
    """
    pricing_service = PricingService(db)
    tier_service = TierService(db)

    # Get user's current tier
    current_tier_name = await tier_service.get_user_tier_name(current_user.user_id)
    current_tier = await tier_service.get_tier_by_name(current_tier_name)
    current_sort_order = current_tier.sort_order if current_tier else 0

    # Get all pricing tiers
    all_tiers = await pricing_service.get_all_pricing_tiers()

    # Filter to upgrades only
    eligible_plans = [
        tier for tier in all_tiers
        if tier.sort_order > current_sort_order and tier.pricing is not None
    ]

    return UpgradeEligiblePlansResponse(
        current_tier=current_tier_name,
        current_sort_order=current_sort_order,
        eligible_plans=eligible_plans
    )
```

---

### 8.2 Frontend Implementation

**Files to Create**:

| File | Description |
|------|-------------|
| `frontend/app/(dashboard)/dashboard/upgrade/page.tsx` | New upgrade page |
| `frontend/components/upgrade/UpgradePlanCard.tsx` | Plan card component |
| `frontend/components/upgrade/CurrentPlanBadge.tsx` | Current plan badge |
| `frontend/components/upgrade/index.ts` | Barrel export |
| `frontend/lib/api/upgrade.ts` | API client functions |
| `frontend/lib/hooks/useUpgrade.ts` | React Query hooks |

**Files to Modify**:

| File | Changes |
|------|---------|
| `frontend/components/tier/UpgradeBanner.tsx` | Route to `/dashboard/upgrade` |
| `frontend/components/tier/UpgradeModal.tsx` | Route to `/dashboard/upgrade` |
| `frontend/components/pricing/PricingTable.tsx` | Route to `/dashboard/upgrade`, add interval prop |
| `frontend/app/(dashboard)/dashboard/settings/billing/page.tsx` | Route to `/dashboard/upgrade` |
| `frontend/app/pricing/page.tsx` | Fix auth state, add billing toggle |
| `frontend/app/(dashboard)/billing/upgrade/page.tsx` | Add redirect to new page |

---

#### Upgrade Page
```typescript
// frontend/app/(dashboard)/dashboard/upgrade/page.tsx
'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import { Loader2, ArrowLeft } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { useUpgradeOptions, useSubscriptionCheckout } from '@/lib/hooks/useUpgrade';
import { BillingIntervalToggle } from '@/components/pricing/BillingIntervalToggle';
import { UpgradePlanCard } from '@/components/upgrade/UpgradePlanCard';
import { CurrentPlanBadge } from '@/components/upgrade/CurrentPlanBadge';
import { useTierData } from '@/hooks/useTierData';

export default function UpgradePage() {
  const router = useRouter();
  const [billingInterval, setBillingInterval] = useState<'month' | 'year'>('month');

  const { data: upgradeOptions, isLoading } = useUpgradeOptions();
  const { data: tierData } = useTierData();
  const checkoutMutation = useSubscriptionCheckout();

  const handleSelectPlan = async (planId: number) => {
    checkoutMutation.mutate({
      planId,
      billingInterval,
      successUrl: `${window.location.origin}/dashboard/settings/billing?success=true`,
      cancelUrl: `${window.location.origin}/dashboard/upgrade?cancelled=true`,
    });
  };

  if (isLoading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
      </div>
    );
  }

  const eligiblePlans = upgradeOptions?.eligible_plans ?? [];
  const currentTier = upgradeOptions?.current_tier ?? 'free';

  return (
    <div className="container mx-auto py-8 max-w-4xl">
      {/* Header */}
      <div className="mb-8">
        <Button
          variant="ghost"
          onClick={() => router.back()}
          className="mb-4"
        >
          <ArrowLeft className="h-4 w-4 mr-2" />
          Back
        </Button>
        <h1 className="text-3xl font-bold">Upgrade Your Plan</h1>
        <p className="text-muted-foreground mt-2">
          Choose the plan that fits your podcasting needs
        </p>
      </div>

      {/* Current Plan */}
      <CurrentPlanBadge
        tierName={currentTier}
        tierDisplayName={tierData?.tierDisplayName ?? 'Free Tier'}
        className="mb-6"
      />

      {/* Billing Toggle */}
      {eligiblePlans.length > 0 && (
        <div className="flex justify-center mb-8">
          <BillingIntervalToggle
            value={billingInterval}
            onIntervalChange={setBillingInterval}
            savingsPercent={17}
          />
        </div>
      )}

      {/* Plan Cards */}
      {eligiblePlans.length > 0 ? (
        <div className="grid md:grid-cols-2 gap-6">
          {eligiblePlans.map((plan) => (
            <UpgradePlanCard
              key={plan.tierName}
              tier={plan}
              billingInterval={billingInterval}
              onSelect={handleSelectPlan}
              isLoading={checkoutMutation.isPending}
            />
          ))}
        </div>
      ) : (
        <div className="text-center py-12 bg-muted/30 rounded-lg">
          <p className="text-muted-foreground">
            You're on our highest tier! No upgrades available.
          </p>
          <Button
            variant="outline"
            onClick={() => router.push('/dashboard/settings/billing')}
            className="mt-4"
          >
            Manage Subscription
          </Button>
        </div>
      )}
    </div>
  );
}
```

---

#### useUpgrade Hook
```typescript
// frontend/lib/hooks/useUpgrade.ts
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '@/lib/api/client';
import { toast } from 'sonner';

interface UpgradeOptionsResponse {
  current_tier: string;
  current_sort_order: number;
  eligible_plans: PricingTier[];
}

interface CheckoutRequest {
  planId: number;
  billingInterval: 'month' | 'year';
  successUrl: string;
  cancelUrl: string;
}

interface CheckoutResponse {
  checkout_url: string;
  session_id: string;
}

export function useUpgradeOptions() {
  return useQuery<UpgradeOptionsResponse>({
    queryKey: ['pricing', 'upgrade-options'],
    queryFn: async () => {
      const response = await apiClient.get('/pricing/upgrade-options');
      return response.data;
    },
    staleTime: 1000 * 60 * 60, // 1 hour
  });
}

export function useSubscriptionCheckout() {
  const queryClient = useQueryClient();

  return useMutation<CheckoutResponse, Error, CheckoutRequest>({
    mutationFn: async (request) => {
      const response = await apiClient.post('/billing/subscriptions/checkout', {
        plan_id: request.planId,
        billing_interval: request.billingInterval,
        success_url: request.successUrl,
        cancel_url: request.cancelUrl,
      });
      return response.data;
    },
    onSuccess: (data) => {
      // Redirect to Stripe Checkout
      window.location.href = data.checkout_url;
    },
    onError: (error) => {
      toast.error('Failed to start checkout', {
        description: error.message || 'Please try again',
      });
    },
  });
}
```

---

### 8.3 CTA Routing Updates

All upgrade CTAs must route to `/dashboard/upgrade`:

```typescript
// frontend/components/tier/UpgradeBanner.tsx (line ~127)
// Change from:
onClick={() => router.push("/pricing")}
// To:
onClick={() => router.push("/dashboard/upgrade")}

// frontend/components/tier/UpgradeModal.tsx (line ~67)
// Change from:
router.push("/settings/billing?upgrade=pro");
// To:
router.push("/dashboard/upgrade");

// frontend/components/pricing/PricingTable.tsx (lines 39-45)
// Change from:
const handleUpgrade = (tierName: string) => {
  if (!isAuthenticated) {
    router.push(`/signup?upgrade=${tierName}`);
  } else {
    router.push(`/settings/billing?upgrade=${tierName}`);
  }
};
// To:
const handleUpgrade = (tierName: string) => {
  if (!isAuthenticated) {
    router.push('/signup?redirect=/dashboard/upgrade');
  } else {
    router.push('/dashboard/upgrade');
  }
};

// frontend/app/(dashboard)/dashboard/settings/billing/page.tsx (line ~219)
// Change from:
onClick={() => router.push(`/pricing?upgrade=${upgradeTier.tierName}`)}
// To:
onClick={() => router.push('/dashboard/upgrade')}
```

---

## 9. Rollback Plan

### Rollback Triggers
- [ ] Stripe Checkout integration fails
- [ ] Users cannot complete upgrade flow
- [ ] Payment processing errors
- [ ] Critical security vulnerability

---

### 9.1 Rollback Steps

**Step 1: Revert Frontend Routes**
```bash
# Revert CTA changes to use old routing
git revert <commit-sha-of-cta-updates>
```

**Step 2: Remove New Endpoints**
```bash
# If needed, disable new endpoints by removing routes
# Keep old /billing/upgrade wizard functional
```

**Step 3: Verify Old Flow Works**
```bash
# Test old upgrade wizard at /billing/upgrade
# Verify Stripe Elements form still works
```

---

## 10. Acceptance Criteria

### Functional Criteria
- [ ] User can navigate to `/dashboard/upgrade` and see upgrade options
- [ ] Billing interval toggle switches between monthly/annual pricing
- [ ] Free user sees Pro plan as upgrade option
- [ ] Pro user sees empty upgrade list (or future higher tiers)
- [ ] Clicking upgrade redirects to Stripe Checkout
- [ ] After successful payment, user returns to billing page with success message
- [ ] All existing upgrade CTAs route to `/dashboard/upgrade`
- [ ] Public `/pricing` page shows correct auth state

### Technical Criteria
- [ ] POST `/billing/subscriptions/checkout` returns 201 with checkout_url
- [ ] GET `/pricing/upgrade-options` filters by sort_order correctly
- [ ] Annual plan seeded with plan_group_id = 1
- [ ] No circular redirects between pages
- [ ] Stripe Checkout handles subscription mode correctly

---

## 11. Definition of Done

### Code Quality
- [ ] TDD followed (tests written before implementation)
- [ ] All tests pass (100% pass rate)
- [ ] Test coverage >= 85%
- [ ] No linting errors (`ruff check` passes)
- [ ] No type errors (`mypy` passes)
- [ ] No security vulnerabilities (`bandit` scan clean)

### Documentation
- [ ] This design document complete
- [ ] API changes documented in `docs/api-design.md`
- [ ] No DB schema changes needed
- [ ] Code comments for complex logic
- [ ] Docstrings for all public functions

### Database
- [x] No Alembic migration needed (seed data only)
- [ ] Seed data updated with annual plan
- [ ] Seed file tested (idempotent)

### API Alignment
- [ ] Backend endpoints match frontend URLs
- [ ] Request/response schemas match TypeScript types
- [ ] OpenAPI schema validated

### Code Review
- [ ] Implementation report generated
- [ ] Code review report generated
- [ ] Code review PASSED (zero CRITICAL, zero HIGH)

### Deployment Ready
- [ ] Feature works locally
- [ ] E2E tests pass
- [ ] Rollback procedure documented

---

## Cross-References

### Related Documents
- **Implementation Prompt**: `docs/prompts/F089-backend-implementation-prompt.md`
- **Frontend Implementation Prompt**: `docs/prompts/F089-frontend-implementation-prompt.md`
- **Review Prompt**: `docs/prompts/F089-review-prompt.md`
- **Agent Launch**: `docs/prompts/F089-agent-launch.md`

### Related Features
- **Depends On**: F047 (Stripe), F048 (Tiers), F082 (Annual)
- **Related**: F084 (Minute Packages - uses same Stripe Checkout pattern)

---

**Document End**
