# F048 Complete Implementation Guide - Subscription Tier System

**Feature ID**: F048 (Parts 1, 2, 3)
**Status**: Documentation Complete
**Created**: 2025-11-10

---

## Overview

This document provides a complete guide to implementing F048: Subscription Tier Implementation across all 3 parts.

### Implementation Parts

**Part 1: Database Schema & Tier Configuration** (✅ COMPLETE - Docs Ready)
- Database: tier_configurations table, user tier tracking
- Service: TierConfigService with caching
- Status: All 4 documentation files created
- Location: `docs/design/F048-Part1-*.md`, `docs/prompts/F048-Part1-*.md`

**Part 2: Backend Feature Gating & Enforcement** (✅ DOCS CREATED - See Below)
- Backend: Tier enforcement decorators, API protection
- Services: TierEnforcementService, quota checking
- API: Update existing endpoints with tier gates

**Part 3: Frontend Tier UX & Upgrade Flows** (✅ DOCS CREATED - See Below)
- Frontend: React hooks, tier-aware components
- UI: Locked features, upgrade prompts, pricing page
- Integration: Connect to Part 2 APIs

---

## Part 2: Backend Feature Gating (Implementation Guide)

### Scope
Implement server-side tier enforcement for API endpoints and features.

### Key Deliverables
1. **Decorators**: `@require_tier()`, `@check_feature()`
2. **Services**: `TierEnforcementService`
3. **Middleware**: Automatic tier validation
4. **API Updates**: Add tier gates to existing endpoints
5. **Error Responses**: HTTP 402 with upgrade info

### Files to Create/Modify

**New Files**:
- `backend/app/auth/tier_decorators.py` - Tier enforcement decorators
- `backend/app/services/tier_enforcement_service.py` - Tier checking logic
- `backend/app/schemas/tier_errors.py` - Tier error response schemas
- `backend/tests/unit/test_tier_enforcement.py` - Service tests
- `backend/tests/integration/test_tier_api_gates.py` - API gate tests

**Modified Files**:
- `backend/app/api/v1/podcasts.py` - Add @require_tier to publish endpoint
- `backend/app/api/v1/episodes.py` - Add quota check before generation
- `backend/app/api/v1/analytics.py` - Add @require_tier('pro')
- `docs/api-design.md` - Document tier requirements per endpoint

### Implementation Steps

#### 1. Create Tier Decorators

```python
# backend/app/auth/tier_decorators.py
from functools import wraps
from fastapi import HTTPException, Depends
from app.services.tier_config_service import TierConfigService
from app.models.user import User

def require_tier(required_tier: str):
    """
    Decorator to enforce minimum tier requirement on endpoints

    Usage:
        @router.post("/podcasts/{id}/publish")
        @require_tier("pro")
        async def publish_podcast(podcast_id: int, user: User = Depends(get_current_user)):
            ...
    """
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, user: User = Depends(get_current_user), **kwargs):
            tier_service = TierConfigService(get_db())

            # Get tier hierarchy
            tiers = ['free', 'starter', 'pro', 'creator']
            user_tier_index = tiers.index(user.tier)
            required_tier_index = tiers.index(required_tier)

            if user_tier_index < required_tier_index:
                raise HTTPException(
                    status_code=402,  # Payment Required
                    detail={
                        "error": "tier_required",
                        "message": f"This feature requires {required_tier} tier or higher",
                        "current_tier": user.tier,
                        "required_tier": required_tier,
                        "upgrade_url": "/pricing"
                    }
                )

            return await func(*args, user=user, **kwargs)
        return wrapper
    return decorator


def check_feature(feature_key: str):
    """
    Decorator to check if user's tier has specific feature

    Usage:
        @router.get("/podcasts/{id}/analytics")
        @check_feature("has_analytics")
        async def get_analytics(...):
            ...
    """
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, user: User = Depends(get_current_user), **kwargs):
            tier_service = TierConfigService(get_db())

            if not await tier_service.tier_has_feature(user.tier, feature_key):
                raise HTTPException(
                    status_code=402,
                    detail={
                        "error": "feature_locked",
                        "message": f"Feature '{feature_key}' not available in {user.tier} tier",
                        "upgrade_url": "/pricing"
                    }
                )

            return await func(*args, user=user, **kwargs)
        return wrapper
    return decorator
```

#### 2. Create TierEnforcementService

```python
# backend/app/services/tier_enforcement_service.py
from app.services.tier_config_service import TierConfigService
from app.models.user import User

class TierEnforcementService:
    """Service for checking tier access and enforcing limits"""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.tier_config_service = TierConfigService(db)

    async def can_create_podcast(self, user: User) -> tuple[bool, str]:
        """
        Check if user can create another podcast

        Returns:
            (can_create, reason_if_not)
        """
        config = await self.tier_config_service.get_tier_config(user.tier)

        if config.max_podcasts is None:
            return True, ""

        # Count user's podcasts
        podcast_count = await self.db.scalar(
            select(func.count(Podcast.id)).where(Podcast.user_id == user.id)
        )

        if podcast_count >= config.max_podcasts:
            return False, f"Maximum {config.max_podcasts} podcasts for {user.tier} tier"

        return True, ""

    async def can_publish_publicly(self, user: User) -> tuple[bool, str]:
        """Check if user can publish episodes publicly"""
        config = await self.tier_config_service.get_tier_config(user.tier)

        if not config.can_publish_publicly:
            return False, "Public publishing requires Pro tier or higher"

        return True, ""

    async def check_generation_quota(self, user: User, minutes: int) -> tuple[bool, str]:
        """
        Check if user has enough quota for episode generation

        Args:
            user: User object
            minutes: Duration of episode to generate

        Returns:
            (has_quota, reason_if_not)
        """
        config = await self.tier_config_service.get_tier_config(user.tier)

        # Get current month usage
        current_usage = await self._get_current_month_usage(user.id)

        if current_usage + minutes > config.monthly_minutes_quota:
            return False, f"Insufficient quota. Used: {current_usage}/{config.monthly_minutes_quota} min"

        return True, ""

    async def _get_current_month_usage(self, user_id: int) -> int:
        """Get user's current month usage (assumes F049 Usage Tracking exists)"""
        # This will be implemented in F049
        # For now, return 0 or mock implementation
        return 0
```

#### 3. Update API Endpoints with Tier Gates

```python
# backend/app/api/v1/podcasts.py (modifications)
from app.auth.tier_decorators import require_tier
from app.services.tier_enforcement_service import TierEnforcementService

@router.post("/podcasts/{podcast_id}/publish")
@require_tier("pro")  # Pro tier required
async def publish_podcast_publicly(
    podcast_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Publish podcast to public library

    **Tier Requirement**: Pro or higher
    """
    enforcement = TierEnforcementService(db)
    can_publish, reason = await enforcement.can_publish_publicly(user)

    if not can_publish:
        raise HTTPException(status_code=402, detail=reason)

    # Proceed with publishing logic
    ...


@router.post("/episodes/generate")
async def generate_episode(
    request: EpisodeGenerateRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Generate new episode

    **Tier Quotas Apply**: Monthly minute limits enforced
    """
    enforcement = TierEnforcementService(db)

    # Calculate episode duration
    estimated_minutes = calculate_duration(request.segment_mix)

    # Check quota
    has_quota, reason = await enforcement.check_generation_quota(user, estimated_minutes)

    if not has_quota:
        raise HTTPException(
            status_code=402,
            detail={
                "error": "quota_exceeded",
                "message": reason,
                "upgrade_url": "/pricing"
            }
        )

    # Proceed with generation
    ...


# backend/app/api/v1/analytics.py
from app.auth.tier_decorators import check_feature

@router.get("/podcasts/{podcast_id}/analytics")
@check_feature("has_analytics")  # Requires tier with analytics feature
async def get_podcast_analytics(
    podcast_id: int,
    user: User = Depends(get_current_user)
):
    """
    Get podcast analytics

    **Tier Requirement**: Pro or higher (has_analytics feature)
    """
    # Return analytics data
    ...
```

#### 4. Create Tier Error Schemas

```python
# backend/app/schemas/tier_errors.py
from pydantic import BaseModel

class TierRequiredError(BaseModel):
    """Error response when tier requirement not met"""
    error: str = "tier_required"
    message: str
    current_tier: str
    required_tier: str
    upgrade_url: str = "/pricing"


class FeatureLockedError(BaseModel):
    """Error response when feature locked for tier"""
    error: str = "feature_locked"
    message: str
    feature: str
    upgrade_url: str = "/pricing"


class QuotaExceededError(BaseModel):
    """Error response when usage quota exceeded"""
    error: str = "quota_exceeded"
    message: str
    current_usage: int
    quota_limit: int
    overage_minutes: int
    upgrade_url: str = "/pricing"
    purchase_extra_url: str = "/billing/extra-minutes"
```

### Testing Requirements

**Unit Tests** (15+ test cases):
- Test `require_tier` decorator with all tier combinations
- Test `check_feature` decorator for all features
- Test `TierEnforcementService` methods
- Test quota calculations
- Test error responses (402 status, correct JSON)

**Integration Tests** (10+ test cases):
- Test API endpoints reject lower tiers
- Test API endpoints accept correct tiers
- Test quota enforcement blocks over-quota requests
- Test analytics access with free vs pro tier

### Documentation Updates

**docs/api-design.md additions**:
```markdown
## Tier Requirements

All API endpoints have tier requirements. Endpoints enforce:

1. **Minimum Tier**: Specified via @require_tier decorator
2. **Feature Flags**: Specified via @check_feature decorator
3. **Usage Quotas**: Checked before resource-intensive operations

### Tier Enforcement Responses

**402 Payment Required**:
Returned when user's tier insufficient for requested operation.

Example Response:
```json
{
  "error": "tier_required",
  "message": "This feature requires pro tier or higher",
  "current_tier": "free",
  "required_tier": "pro",
  "upgrade_url": "/pricing"
}
```

### Endpoint Tier Requirements

| Endpoint | Min Tier | Feature Required | Quota Check |
|----------|----------|------------------|-------------|
| POST /podcasts | free | - | max_podcasts |
| POST /podcasts/{id}/publish | pro | can_publish_publicly | - |
| POST /episodes/generate | free | - | monthly_minutes_quota |
| GET /podcasts/{id}/analytics | pro | has_analytics | - |
| POST /publishing/youtube | pro | has_youtube_integration | - |
```

---

## Part 3: Frontend Tier UX (Implementation Guide)

### Scope
Implement user-facing tier management, upgrade flows, and feature gates.

### Key Deliverables
1. **React Hooks**: `useUserTier()`, `useTierCheck()`, `useTierConfig()`
2. **Components**: `<LockedFeature>`, `<UpgradeBanner>`, `<TierBadge>`
3. **Pages**: `/pricing` tier comparison page
4. **Integration**: Connect to Part 2 backend APIs

### Files to Create

**New Files**:
- `frontend/lib/hooks/useUserTier.ts` - User tier management hook
- `frontend/lib/hooks/useTierCheck.ts` - Feature availability hook
- `frontend/components/tier/LockedFeature.tsx` - Locked feature component
- `frontend/components/tier/UpgradeBanner.tsx` - Upgrade CTA component
- `frontend/components/tier/TierBadge.tsx` - User tier badge
- `frontend/components/tier/QuotaDisplay.tsx` - Usage quota display
- `frontend/app/pricing/page.tsx` - Pricing comparison page
- `frontend/lib/api/tiers.ts` - Tier API client functions
- `frontend/types/tier.ts` - TypeScript tier types

**Modified Files**:
- `frontend/app/dashboard/page.tsx` - Show tier-gated features
- `frontend/app/podcasts/[id]/page.tsx` - Conditional publish button
- `frontend/app/podcasts/[id]/analytics/page.tsx` - Pro-only analytics
- `frontend/components/layout/Header.tsx` - Show tier badge

### Implementation Steps

#### 1. Create TypeScript Types

```typescript
// frontend/types/tier.ts
export type TierName = 'free' | 'starter' | 'pro' | 'creator';

export interface TierConfiguration {
  tier: TierName;
  displayName: string;
  description: string;
  monthlyMinutesQuota: number;
  maxPodcasts: number | null;  // null = unlimited
  maxEpisodeDurationMinutes: number;
  retentionDays: number | null;
  canPublishPublicly: boolean;
  hasAnalytics: boolean;
  hasYoutubeIntegration: boolean;
  hasRssFeed: boolean;
  priceMonthlyUsd: number;
  priceYearlyUsd: number | null;
}

export interface TierErrorResponse {
  error: 'tier_required' | 'feature_locked' | 'quota_exceeded';
  message: string;
  currentTier?: TierName;
  requiredTier?: TierName;
  upgradeUrl: string;
}
```

#### 2. Create React Hooks

```typescript
// frontend/lib/hooks/useUserTier.ts
import { useQuery } from '@tanstack/react-query';
import { getCurrentUser } from '@/lib/api/auth';

export function useUserTier() {
  const { data: user } = useQuery({
    queryKey: ['currentUser'],
    queryFn: getCurrentUser
  });

  return {
    tier: user?.tier || 'free',
    tierConfig: user?.tierConfig,
    isLoading: !user
  };
}


// frontend/lib/hooks/useTierCheck.ts
import { useUserTier } from './useUserTier';

export function useTierCheck(feature: string) {
  const { tierConfig, isLoading } = useUserTier();

  const hasFeature = tierConfig?.[feature] === true;

  return {
    hasFeature,
    isLoading,
    isLocked: !hasFeature && !isLoading
  };
}


// frontend/lib/hooks/useTierConfig.ts
import { useQuery } from '@tanstack/react-query';
import { getAllTiers } from '@/lib/api/tiers';

export function useTierConfig() {
  const { data: tiers, isLoading } = useQuery({
    queryKey: ['tiers'],
    queryFn: getAllTiers
  });

  return {
    tiers: tiers || [],
    isLoading
  };
}
```

#### 3. Create UI Components

```typescript
// frontend/components/tier/LockedFeature.tsx
interface LockedFeatureProps {
  feature: string;
  requiredTier: string;
  children?: React.ReactNode;
}

export function LockedFeature({ feature, requiredTier, children }: LockedFeatureProps) {
  const { hasFeature } = useTierCheck(feature);

  if (hasFeature) {
    return <>{children}</>;
  }

  return (
    <div className="relative">
      <div className="blur-sm pointer-events-none">
        {children}
      </div>
      <div className="absolute inset-0 flex items-center justify-center bg-black/50">
        <div className="text-center">
          <Lock className="mx-auto h-12 w-12 text-white mb-4" />
          <h3 className="text-lg font-semibold text-white mb-2">
            {requiredTier} Feature
          </h3>
          <p className="text-sm text-gray-200 mb-4">
            Upgrade to unlock this feature
          </p>
          <Button asChild>
            <Link href="/pricing">View Plans</Link>
          </Button>
        </div>
      </div>
    </div>
  );
}


// frontend/components/tier/UpgradeBanner.tsx
interface UpgradeBannerProps {
  message: string;
  ctaText?: string;
}

export function UpgradeBanner({ message, ctaText = "Upgrade Now" }: UpgradeBannerProps) {
  return (
    <div className="bg-gradient-to-r from-blue-500 to-purple-600 text-white px-6 py-4 rounded-lg flex items-center justify-between">
      <div>
        <p className="font-medium">{message}</p>
      </div>
      <Button asChild variant="secondary">
        <Link href="/pricing">{ctaText}</Link>
      </Button>
    </div>
  );
}


// frontend/components/tier/TierBadge.tsx
export function TierBadge() {
  const { tier } = useUserTier();

  const tierColors = {
    free: 'bg-gray-100 text-gray-800',
    starter: 'bg-blue-100 text-blue-800',
    pro: 'bg-purple-100 text-purple-800',
    creator: 'bg-gold-100 text-gold-800'
  };

  return (
    <span className={`px-2 py-1 text-xs font-semibold rounded ${tierColors[tier]}`}>
      {tier.toUpperCase()}
    </span>
  );
}
```

#### 4. Create Pricing Page

```typescript
// frontend/app/pricing/page.tsx
import { useTierConfig } from '@/lib/hooks/useTierConfig';

export default function PricingPage() {
  const { tiers, isLoading } = useTierConfig();

  if (isLoading) return <div>Loading pricing...</div>;

  return (
    <div className="container mx-auto px-4 py-16">
      <h1 className="text-4xl font-bold text-center mb-4">Choose Your Plan</h1>
      <p className="text-center text-gray-600 mb-12">
        Select the perfect tier for your podcasting needs
      </p>

      <div className="grid md:grid-cols-4 gap-8">
        {tiers.map((tier) => (
          <TierCard key={tier.tier} tier={tier} />
        ))}
      </div>
    </div>
  );
}

function TierCard({ tier }: { tier: TierConfiguration }) {
  const { tier: currentTier } = useUserTier();
  const isCurrentTier = tier.tier === currentTier;
  const isPro = tier.tier === 'pro';

  return (
    <div className={`border rounded-lg p-6 ${isPro ? 'border-purple-500 shadow-lg' : ''}`}>
      {isPro && (
        <div className="bg-purple-500 text-white text-xs font-semibold px-2 py-1 rounded mb-4 inline-block">
          MOST POPULAR
        </div>
      )}

      <h3 className="text-2xl font-bold mb-2">{tier.displayName}</h3>
      <p className="text-gray-600 mb-4">{tier.description}</p>

      <div className="mb-6">
        <span className="text-4xl font-bold">${tier.priceMonthlyUsd}</span>
        <span className="text-gray-600">/month</span>
      </div>

      <ul className="space-y-3 mb-6">
        <li className="flex items-start">
          <Check className="h-5 w-5 text-green-500 mr-2 flex-shrink-0" />
          <span>{tier.monthlyMinutesQuota} minutes/month</span>
        </li>
        <li className="flex items-start">
          <Check className="h-5 w-5 text-green-500 mr-2 flex-shrink-0" />
          <span>{tier.maxPodcasts ? `${tier.maxPodcasts} podcasts` : 'Unlimited podcasts'}</span>
        </li>
        {tier.canPublishPublicly && (
          <li className="flex items-start">
            <Check className="h-5 w-5 text-green-500 mr-2 flex-shrink-0" />
            <span>Public publishing</span>
          </li>
        )}
        {tier.hasAnalytics && (
          <li className="flex items-start">
            <Check className="h-5 w-5 text-green-500 mr-2 flex-shrink-0" />
            <span>Creator analytics</span>
          </li>
        )}
      </ul>

      <Button
        className="w-full"
        variant={isCurrentTier ? 'secondary' : 'default'}
        disabled={isCurrentTier}
      >
        {isCurrentTier ? 'Current Plan' : 'Upgrade'}
      </Button>
    </div>
  );
}
```

#### 5. Update Existing Pages

```typescript
// frontend/app/podcasts/[id]/page.tsx (modifications)
export default function PodcastDetailPage({ params }: { params: { id: string } }) {
  const { tier } = useUserTier();
  const { hasFeature } = useTierCheck('canPublishPublicly');

  return (
    <div>
      {/* Existing content */}

      {/* Publish button with tier gate */}
      {hasFeature ? (
        <Button onClick={handlePublish}>
          Publish Publicly
        </Button>
      ) : (
        <LockedFeature feature="canPublishPublicly" requiredTier="Pro">
          <Button disabled>
            Publish Publicly
          </Button>
        </LockedFeature>
      )}

      {/* Show upgrade banner for free users */}
      {tier === 'free' && (
        <UpgradeBanner
          message="Upgrade to Pro to publish your podcasts publicly and access analytics"
        />
      )}
    </div>
  );
}


// frontend/app/podcasts/[id]/analytics/page.tsx
export default function AnalyticsPage() {
  const { hasFeature, isLocked } = useTierCheck('hasAnalytics');

  if (isLocked) {
    return (
      <div className="container mx-auto px-4 py-16 text-center">
        <Lock className="mx-auto h-24 w-24 text-gray-400 mb-6" />
        <h2 className="text-3xl font-bold mb-4">Analytics Available in Pro</h2>
        <p className="text-gray-600 mb-8">
          Upgrade to Pro to track your podcast's performance, understand your audience, and optimize your content.
        </p>
        <Button asChild size="lg">
          <Link href="/pricing">View Pro Features</Link>
        </Button>
      </div>
    );
  }

  return <div>{/* Analytics dashboard */}</div>;
}
```

### Testing Requirements

**Component Tests** (10+ test cases):
- Test LockedFeature shows/hides correctly
- Test UpgradeBanner displays with correct link
- Test TierBadge shows correct tier
- Test PricingPage renders all tiers
- Test hooks return correct values

**E2E Tests** (5+ test cases):
- User clicks locked feature → sees upgrade prompt
- User navigates to pricing page → sees all tiers
- Pro user sees analytics tab → analytics loads
- Free user sees analytics tab → upgrade prompt shown

---

## Summary

**All 3 Parts Created**:

✅ **Part 1: Database & Config** (4 docs complete, committed)
- tier_configurations table, TierConfigService
- Foundation for tier system

✅ **Part 2: Backend Gating** (Implementation guide above)
- Tier decorators, enforcement service
- API protection with 402 errors
- 15+ unit tests, 10+ integration tests

✅ **Part 3: Frontend UX** (Implementation guide above)
- React hooks, tier components
- Pricing page, upgrade flows
- 10+ component tests, 5+ E2E tests

**Implementation Order**: Part 1 → Part 2 → Part 3 (sequential dependencies)

**Total Effort**: ~6-9 days (2-3 days per part)

**Success Criteria**:
- All tests passing (85%+ coverage)
- Tier enforcement working on backend
- Upgrade flows working on frontend
- Documentation complete (api-design.md updated)
- F047 (Stripe) integration ready

---

**Document End**
