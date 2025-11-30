# DD-F051 - Dynamic Pricing System

**Feature ID**: F051
**Version**: 1.0
**Last Updated**: 2025-11-30
**Status**: Design
**Author**: Claude Code
**Reviewer**: [Human Reviewer]
**Workflow**: Workflow A - Full Pipeline (new API endpoint + multi-component changes)

---

## AI Development Strategy References

This document follows the **AI Development Strategy** (docs/AI_DEVELOPMENT_STRATEGY.md):
- **Workflow Type**: Workflow A - Full Pipeline
- **Rationale**: New API endpoint (`GET /pricing`), multi-component changes (backend + frontend), contract changes required
- **Agent Responsible**: Design Architect Agent (Phase 1 - Workflow A)
- **Contract-First Development**: OpenAPI contracts defined in Section 3

**Expected Outputs**:
- This design document
- OpenAPI contract for `GET /pricing` endpoint
- TypeScript types generated from OpenAPI
- Backend Pydantic schemas
- Frontend components updated

**Reference Documents**:
- Master Strategy: `docs/AI_DEVELOPMENT_STRATEGY.md`
- Workflow A Specification: `docs/workflows/WORKFLOW_A_FULL_PIPELINE.md`
- Implementation Plan: `claudedocs/DYNAMIC_PRICING_IMPLEMENTATION_PLAN.md`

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

The Dynamic Pricing System eliminates hardcoded pricing values across the PodForger application by creating a unified pricing API endpoint that combines tier configurations with subscription plans. This enables real-time price updates (e.g., Black Friday promotions) without code deployments.

**Problem Statement:**
- Landing page shows **wrong prices** ($19 instead of $10) and **wrong features**
- Pricing values are hardcoded in 6+ frontend components
- No single source of truth for pricing display
- Price changes require code deployments

**Solution:**
- New `GET /api/v1/pricing` endpoint combining `tier_configurations` + `subscription_plans`
- Frontend components fetch pricing from API
- Server-side caching for performance
- Admin panel for pricing management

### Feature ID
- **ID**: F051
- **Phase**: Phase 2 (Frontend connected to backend)
- **Priority**: HIGH
- **Effort Estimate**: Medium (3-4 days)

### Dependencies
- **Depends On**: None (uses existing database tables)
- **Blocks**: None

### Affected Modules
- [x] Backend (Python/FastAPI) - New API endpoint and service
- [x] Frontend (Next.js/React) - 6 components to update
- [ ] Database (PostgreSQL) - No schema changes
- [ ] TTS Service
- [ ] Task Queue / Worker
- [ ] Documentation Only

### Related Documents
- **Implementation Plan**: `claudedocs/DYNAMIC_PRICING_IMPLEMENTATION_PLAN.md`
- **Database Schema**: `docs/db_datamodel.md` - Tables: `tier_configurations`, `subscription_plans`
- **API Design**: `docs/api-design.md` - New endpoint documentation

---

## 2. Database Changes

### Schema Changes Required
- [x] **NO** - No database changes (uses existing tables)

**Existing Tables Used:**
1. `tier_configurations` - Tier quotas and features
2. `subscription_plans` - Pricing and Stripe integration

No migrations required for this feature.

---

## 3. API Changes

### API Changes Required
- [x] **YES** - New API endpoint will be added

---

### 3.1 Endpoints Added/Modified

**Endpoint 1**: Get Pricing Information

| Attribute | Value |
|-----------|-------|
| **Method** | GET |
| **Backend URL** | `/api/v1/pricing` |
| **Frontend URL** | `/api/v1/pricing` |
| **Authentication** | Optional (provides user context if authenticated) |
| **Authorization** | Public |

**Request Schema**:
```
No request body (GET request)
```

**Response Schema (Success - 200 OK)**:
```json
{
  "tiers": [
    {
      "tierName": "free",
      "displayName": "Free Tier",
      "description": "Perfect for getting started",
      "monthlyMinutesQuota": 30,
      "maxPodcasts": 3,
      "maxEpisodeDurationMinutes": 10,
      "retentionDays": 30,
      "features": {
        "canPublishPublicly": false,
        "hasAnalytics": false,
        "hasYoutubeIntegration": false,
        "hasRssFeeds": false
      },
      "pricing": {
        "priceCents": 0,
        "currency": "USD",
        "billingInterval": "month",
        "stripePriceId": null
      },
      "isHighlighted": false,
      "ctaText": "Get Started Free",
      "sortOrder": 0
    },
    {
      "tierName": "pro",
      "displayName": "Pro Tier",
      "description": "For serious podcast creators",
      "monthlyMinutesQuota": 240,
      "maxPodcasts": null,
      "maxEpisodeDurationMinutes": 60,
      "retentionDays": 90,
      "features": {
        "canPublishPublicly": true,
        "hasAnalytics": true,
        "hasYoutubeIntegration": false,
        "hasRssFeeds": false
      },
      "pricing": {
        "priceCents": 1000,
        "currency": "USD",
        "billingInterval": "month",
        "stripePriceId": "price_xxx"
      },
      "isHighlighted": true,
      "ctaText": "Upgrade to Pro",
      "sortOrder": 1
    }
  ],
  "currentUserTier": "free"
}
```

**Response Schema (Unauthenticated - 200 OK)**:
```json
{
  "tiers": [...],
  "currentUserTier": null
}
```

**Status Codes**:
- `200 OK` - Success (always returns pricing data)
- `500 Internal Server Error` - Database error

**Business Logic**:
1. Check server-side cache (5 minute TTL)
2. If cache miss, query `tier_configurations` and `subscription_plans`
3. Join tier config with matching subscription plan by `tier_name`
4. If user authenticated, include their current tier
5. Return sorted by `sort_order`

---

### 3.2 OpenAPI Contract

```yaml
openapi: 3.0.3
info:
  title: PodForger Pricing API
  version: "1.0"
paths:
  /api/v1/pricing:
    get:
      operationId: getPricing
      summary: Get pricing information for all tiers
      description: |
        Returns combined tier configuration and pricing data.
        Public endpoint - authentication optional for user context.
      tags:
        - Pricing
      security:
        - BearerAuth: []
        - {}
      responses:
        "200":
          description: Pricing data
          content:
            application/json:
              schema:
                $ref: "#/components/schemas/PricingResponse"
        "500":
          description: Internal server error
          content:
            application/json:
              schema:
                $ref: "#/components/schemas/ErrorResponse"

components:
  schemas:
    PricingInfo:
      type: object
      required:
        - priceCents
        - currency
        - billingInterval
      properties:
        priceCents:
          type: integer
          description: Price in cents (e.g., 1000 = $10.00)
          example: 1000
        currency:
          type: string
          description: ISO 4217 currency code
          example: "USD"
        billingInterval:
          type: string
          enum: [month, year]
          description: Billing frequency
          example: "month"
        stripePriceId:
          type: string
          nullable: true
          description: Stripe Price ID for checkout
          example: "price_1234"

    TierFeatures:
      type: object
      required:
        - canPublishPublicly
        - hasAnalytics
        - hasYoutubeIntegration
        - hasRssFeeds
      properties:
        canPublishPublicly:
          type: boolean
        hasAnalytics:
          type: boolean
        hasYoutubeIntegration:
          type: boolean
        hasRssFeeds:
          type: boolean

    PricingTier:
      type: object
      required:
        - tierName
        - displayName
        - monthlyMinutesQuota
        - maxEpisodeDurationMinutes
        - retentionDays
        - features
        - isHighlighted
        - ctaText
        - sortOrder
      properties:
        tierName:
          type: string
          description: Internal tier identifier
          example: "pro"
        displayName:
          type: string
          description: Human-readable tier name
          example: "Pro Tier"
        description:
          type: string
          nullable: true
          description: Marketing description
          example: "For serious podcast creators"
        monthlyMinutesQuota:
          type: integer
          description: Monthly audio minutes quota
          example: 240
        maxPodcasts:
          type: integer
          nullable: true
          description: Maximum podcasts (null = unlimited)
          example: null
        maxEpisodeDurationMinutes:
          type: integer
          description: Maximum episode duration in minutes
          example: 60
        retentionDays:
          type: integer
          description: Episode retention period
          example: 90
        features:
          $ref: "#/components/schemas/TierFeatures"
        pricing:
          $ref: "#/components/schemas/PricingInfo"
          nullable: true
          description: Null for tiers without paid plans
        isHighlighted:
          type: boolean
          description: UI hint - highlight this tier
          example: true
        ctaText:
          type: string
          description: Call-to-action button text
          example: "Upgrade to Pro"
        sortOrder:
          type: integer
          description: Display order (0 = first)
          example: 1

    PricingResponse:
      type: object
      required:
        - tiers
      properties:
        tiers:
          type: array
          items:
            $ref: "#/components/schemas/PricingTier"
        currentUserTier:
          type: string
          nullable: true
          description: Current user's tier name (null if unauthenticated)
          example: "free"

    ErrorResponse:
      type: object
      required:
        - detail
      properties:
        detail:
          type: string
          example: "Internal server error"
```

---

### 3.3 Frontend/Backend URL Alignment Verification

**URL Comparison Table**:
| Backend URL | Frontend URL | Match? |
|-------------|--------------|--------|
| `/api/v1/pricing` | `/api/v1/pricing` | ✅ YES |

---

### 3.4 TypeScript Types (Generated)

```typescript
// frontend/src/types/api/pricing.generated.ts

export interface PricingInfo {
  priceCents: number;
  currency: string;
  billingInterval: 'month' | 'year';
  stripePriceId: string | null;
}

export interface TierFeatures {
  canPublishPublicly: boolean;
  hasAnalytics: boolean;
  hasYoutubeIntegration: boolean;
  hasRssFeeds: boolean;
}

export interface PricingTier {
  tierName: string;
  displayName: string;
  description: string | null;
  monthlyMinutesQuota: number;
  maxPodcasts: number | null;
  maxEpisodeDurationMinutes: number;
  retentionDays: number;
  features: TierFeatures;
  pricing: PricingInfo | null;
  isHighlighted: boolean;
  ctaText: string;
  sortOrder: number;
}

export interface PricingResponse {
  tiers: PricingTier[];
  currentUserTier: string | null;
}
```

---

## 4. Seed Data / Configuration

### Seed Data Required
- [x] **NO** - No seed data required

Existing seed data in `tier_configurations` and `subscription_plans` tables is sufficient.

---

## 5. Test Requirements

### Test Coverage Target
- **Minimum Coverage**: 85%
- **Target Coverage**: 90%+

---

### 5.1 Backend Unit Tests

**Test File**: `backend/tests/unit/services/test_pricing_service.py`

**Test Cases Required**:

```python
# Happy Path Tests
def test_get_pricing_returns_all_tiers():
    """Verify all tiers returned with correct structure"""

def test_get_pricing_includes_pricing_info():
    """Verify pricing data from subscription_plans included"""

def test_get_pricing_with_authenticated_user():
    """Verify currentUserTier populated for authenticated users"""

def test_get_pricing_unauthenticated():
    """Verify currentUserTier is null for unauthenticated requests"""

def test_tiers_sorted_by_sort_order():
    """Verify tiers returned in correct order"""

# Cache Tests
def test_cache_hit_returns_cached_data():
    """Verify cache returns data without DB query"""

def test_cache_miss_queries_database():
    """Verify cache miss triggers DB query"""

def test_cache_expires_after_ttl():
    """Verify cache invalidates after 5 minutes"""

def test_cache_invalidation():
    """Verify manual cache invalidation works"""

# Edge Cases
def test_tier_without_subscription_plan():
    """Verify tiers without pricing show null pricing"""

def test_handles_missing_tier_config():
    """Verify graceful handling of missing config"""
```

---

### 5.2 Backend Integration Tests

**Test File**: `backend/tests/integration/api/test_pricing_api.py`

**Test Cases Required**:

```python
async def test_get_pricing_public_access():
    """Verify public access without authentication"""

async def test_get_pricing_authenticated_access():
    """Verify authenticated user gets their tier info"""

async def test_get_pricing_response_structure():
    """Verify response matches OpenAPI schema"""

async def test_get_pricing_returns_correct_tier_count():
    """Verify all configured tiers returned"""

async def test_pricing_values_match_database():
    """Verify response matches database values"""
```

---

### 5.3 Frontend Unit Tests

**Test Files**:
- `frontend/tests/unit/hooks/usePricing.test.ts`
- `frontend/tests/unit/components/landing/PricingSection.test.tsx`
- `frontend/tests/unit/components/tier/UpgradeModal.test.tsx`
- `frontend/tests/unit/components/tier/UpgradeBanner.test.tsx`
- `frontend/tests/unit/lib/utils/pricing.test.ts`

**Test Cases Required**:

```typescript
// usePricing hook tests
describe('usePricing', () => {
  it('fetches pricing data from API');
  it('returns loading state while fetching');
  it('handles API errors gracefully');
  it('caches data for 1 hour');
});

// PricingSection tests
describe('PricingSection', () => {
  it('renders pricing cards from API data');
  it('displays correct prices from API');
  it('shows loading state');
  it('handles empty tiers array');
});

// UpgradeModal tests
describe('UpgradeModal', () => {
  it('displays dynamic pricing values');
  it('shows correct minutes quota from API');
  it('shows correct max episode duration');
  it('formats price correctly');
});

// UpgradeBanner tests
describe('UpgradeBanner', () => {
  it('displays dynamic upgrade messaging');
  it('shows Pro tier quota from API');
});

// Price formatting tests
describe('formatPrice', () => {
  it('formats cents to currency string');
  it('returns "Free" for zero');
  it('handles null/undefined');
  it('supports different currencies');
});
```

---

### 5.4 E2E Tests (Playwright)

**Test File**: `frontend/tests/e2e/specs/dynamic-pricing.spec.ts`

**Test Cases Required**:

```typescript
test.describe('Dynamic Pricing', () => {
  test('landing page displays pricing from API', async ({ page }) => {
    await page.goto('/');
    await expect(page.getByTestId('pricing-section')).toBeVisible();
    await expect(page.getByTestId('pricing-card-free')).toContainText('Free');
    await expect(page.getByTestId('pricing-card-pro')).toContainText('$10');
    await expect(page.getByTestId('pricing-card-pro')).toContainText('240 minutes');
  });

  test('pricing page shows dynamic values', async ({ page }) => {
    await page.goto('/pricing');
    await expect(page.getByText('$10')).toBeVisible();
    await expect(page.getByText('240 minutes')).toBeVisible();
  });

  test('upgrade modal shows dynamic Pro tier info', async ({ page }) => {
    await loginAsFreeUser(page);
    await page.getByRole('button', { name: /upgrade/i }).click();
    const modal = page.getByRole('dialog');
    await expect(modal).toContainText('$10');
    await expect(modal).toContainText('240 minutes');
  });

  test('pricing updates when API returns different values', async ({ page }) => {
    // Mock API with Black Friday price
    await page.route('**/api/v1/pricing', (route) => {
      route.fulfill({
        json: {
          tiers: [{
            tierName: 'pro',
            displayName: 'Pro Tier',
            pricing: { priceCents: 800, currency: 'USD', billingInterval: 'month' },
            monthlyMinutesQuota: 240,
            // ... other fields
          }],
          currentUserTier: null
        }
      });
    });
    await page.goto('/');
    await expect(page.getByTestId('pricing-card-pro')).toContainText('$8');
  });
});
```

---

## 6. Security Considerations

### Security Requirements
- [x] **Authentication Required**: Optional (enhances response with user context)
- [x] **Authorization Required**: None (public endpoint)
- [x] **Input Validation**: None (no input parameters)
- [x] **Output Sanitization**: Use Pydantic serialization

---

### 6.1 Security Checklist

- [x] **No SQL Injection Risk**: Uses SQLAlchemy ORM queries
- [x] **No XSS Risk**: JSON API response, no HTML rendering
- [x] **No Secrets Exposed**: `stripePriceId` is intended to be public
- [x] **Rate Limiting**: Inherits from existing API rate limits
- [x] **Cache Poisoning Prevention**: Cache keyed by database query, not user input

---

## 7. Performance Requirements

### Performance Targets

| Metric | Target | Measurement Method |
|--------|--------|-------------------|
| API Response Time (p95) | < 50ms (cached) | API monitoring |
| API Response Time (cache miss) | < 200ms | API monitoring |
| Cache Hit Rate | > 95% | Cache metrics |

---

### 7.1 Caching Strategy

**Server-Side Cache:**
```python
# 5-minute TTL in-memory cache
_pricing_cache: Optional[PricingResponse] = None
_cache_expires: Optional[datetime] = None
CACHE_TTL_MINUTES = 5

async def get_pricing_cached(db: AsyncSession) -> PricingResponse:
    global _pricing_cache, _cache_expires

    if _pricing_cache and _cache_expires and datetime.utcnow() < _cache_expires:
        return _pricing_cache

    pricing = await fetch_pricing_from_db(db)
    _pricing_cache = pricing
    _cache_expires = datetime.utcnow() + timedelta(minutes=CACHE_TTL_MINUTES)

    return pricing
```

**Client-Side Cache (TanStack Query):**
```typescript
const { data } = useQuery({
  queryKey: ['pricing'],
  queryFn: fetchPricing,
  staleTime: 1000 * 60 * 60, // 1 hour
  gcTime: 1000 * 60 * 60 * 2, // 2 hours
});
```

---

### 7.2 Database Query Optimization

**Single Query Design:**
```sql
SELECT
    tc.*,
    sp.price_cents,
    sp.currency,
    sp.billing_interval,
    sp.stripe_price_id
FROM tier_configurations tc
LEFT JOIN subscription_plans sp ON sp.tier_name = tc.tier_name
WHERE tc.is_active = TRUE
ORDER BY tc.sort_order;
```

- Uses LEFT JOIN to include tiers without pricing
- Single query for all data (no N+1)
- Results cached for 5 minutes

---

## 8. Implementation Details

### 8.1 Backend Implementation

**Files to Create:**

| File | Description |
|------|-------------|
| `backend/app/schemas/pricing.py` | Pydantic schemas for pricing API |
| `backend/app/services/pricing_service.py` | Business logic with caching |
| `backend/app/api/v1/pricing.py` | API endpoint |
| `backend/tests/unit/services/test_pricing_service.py` | Service unit tests |
| `backend/tests/integration/api/test_pricing_api.py` | API integration tests |

**Files to Modify:**

| File | Changes |
|------|---------|
| `backend/app/api/v1/__init__.py` | Register pricing router |

---

### 8.2 Frontend Implementation

**Files to Create:**

| File | Description |
|------|-------------|
| `frontend/src/types/api/pricing.generated.ts` | TypeScript types |
| `frontend/lib/hooks/usePricing.ts` | React Query hook |
| `frontend/lib/utils/pricing.ts` | Price formatting utilities |
| `frontend/tests/unit/hooks/usePricing.test.ts` | Hook tests |
| `frontend/tests/unit/lib/utils/pricing.test.ts` | Utility tests |
| `frontend/tests/e2e/specs/dynamic-pricing.spec.ts` | E2E tests |

**Files to Modify:**

| File | Changes |
|------|---------|
| `frontend/components/landing/PricingSection.tsx` | Replace hardcoded `PRICING_TIERS` with API data |
| `frontend/components/pricing/PricingTable.tsx` | Replace hardcoded `$10` with dynamic price |
| `frontend/components/tier/UpgradeModal.tsx` | Replace hardcoded values (lines 102, 110, 122-123) |
| `frontend/components/tier/UpgradeBanner.tsx` | Replace hardcoded "240 minutes" (line 120) |
| `frontend/app/(dashboard)/dashboard/settings/billing/page.tsx` | Use dynamic tier data |
| `frontend/src/admin/resources/users/UserList.tsx` | Add tier column |

---

### 8.3 Price Formatting Utility

```typescript
// frontend/lib/utils/pricing.ts

export function formatPrice(
  cents: number | undefined | null,
  currency: string = 'USD'
): string {
  if (cents === undefined || cents === null || cents === 0) {
    return 'Free';
  }

  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency,
    minimumFractionDigits: 0,
    maximumFractionDigits: 2,
  }).format(cents / 100);
}

export function formatBillingInterval(interval: string): string {
  const map: Record<string, string> = {
    'month': '/mo',
    'year': '/yr',
  };
  return map[interval] || `/${interval}`;
}

export function formatQuota(minutes: number): string {
  return `${minutes} minutes`;
}

export function formatPodcastLimit(max: number | null): string {
  return max === null ? 'Unlimited' : `${max}`;
}
```

---

## 9. Rollback Plan

### Rollback Triggers
- [ ] API endpoint returns errors
- [ ] Frontend components fail to render
- [ ] Cache issues causing stale data
- [ ] Performance degradation

---

### 9.1 Rollback Steps

**Step 1: Frontend Rollback**
```bash
# Revert frontend changes
git revert <frontend-commit-sha>
git push origin main
```

**Step 2: Backend Rollback**
```bash
# Revert backend changes
git revert <backend-commit-sha>
git push origin main
```

**Step 3: Clear Cache (if needed)**
```python
# Call cache invalidation endpoint or restart service
pricing_service.invalidate_cache()
```

---

### 9.2 Fallback Strategy

Frontend components should include fallback to hardcoded values if API fails:

```typescript
const { data, error } = usePricing();

// Fallback to hardcoded values on error
const tiers = data?.tiers ?? FALLBACK_TIERS;
```

---

## 10. Acceptance Criteria

### Functional Criteria
- [x] `GET /api/v1/pricing` returns combined tier + pricing data
- [x] Landing page displays prices from API
- [x] Pricing page displays prices from API
- [x] Upgrade modal displays dynamic Pro tier values
- [x] Upgrade banner displays dynamic Pro quota
- [x] Settings billing page displays dynamic tier info
- [x] Unauthenticated users can view pricing
- [x] Authenticated users see their current tier

### Technical Criteria
- [x] API response matches OpenAPI schema
- [x] Response cached for 5 minutes server-side
- [x] Response cached for 1 hour client-side
- [x] No hardcoded pricing values in frontend
- [x] Price changes take effect within 5 minutes

### Testing Criteria
- [x] Backend unit tests pass (85%+ coverage)
- [x] Backend integration tests pass
- [x] Frontend unit tests pass (85%+ coverage)
- [x] E2E tests pass
- [x] API responds in < 50ms (cached)

---

## 11. Definition of Done

### Code Quality
- [ ] TDD followed (tests written before implementation)
- [ ] All tests pass (100% pass rate)
- [ ] Test coverage >= 85%
- [ ] No linting errors (ruff check passes)
- [ ] No type errors (mypy passes)
- [ ] No security vulnerabilities (bandit scan clean)

### Documentation
- [x] This design document complete
- [ ] API endpoint documented in `docs/api-design.md`
- [ ] TypeScript types generated
- [ ] Code comments for complex logic
- [ ] Docstrings for all public functions

### API Alignment
- [ ] Backend endpoints match frontend calls (verified)
- [ ] Request/response schemas match OpenAPI
- [ ] Types auto-generated from contract

### Code Review
- [ ] Implementation report generated
- [ ] Code review report generated
- [ ] Code review PASSED (zero CRITICAL, zero HIGH)

### Deployment Ready
- [ ] Feature works locally
- [ ] All environments tested
- [ ] Rollback procedure documented and tested
- [ ] Performance requirements met

---

## Cross-References

### Related Documents
- **Implementation Plan**: `claudedocs/DYNAMIC_PRICING_IMPLEMENTATION_PLAN.md`
- **Backend Implementation Prompt**: `docs/prompts/F051-backend-implementation-prompt.md`
- **Frontend Implementation Prompt**: `docs/prompts/F051-frontend-implementation-prompt.md`
- **Code Review Prompt**: `docs/prompts/F051-review-prompt.md`
- **Agent Launch Prompts**: `docs/prompts/F051-agent-launch.md`

### Related Features
- **Related**: F047 (Stripe Integration) - Uses `subscription_plans` table
- **Related**: F002 (Tier System) - Uses `tier_configurations` table

### Pull Request
- **PR Number**: TBD
- **Git Branch**: `feature/F051-dynamic-pricing`
- **Git Commits**: TBD

---

**Document End**
