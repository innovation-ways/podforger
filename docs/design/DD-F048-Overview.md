# F048: Subscription Tier Implementation - Design Overview

**Feature**: Tier-based feature access control and quota enforcement
**Type**: Pre-Launch Mandatory
**Effort**: 3-4 days
**Workflow**: Workflow A (Full Pipeline - 9 phases)
**Status**: Design Phase
**Created**: 2025-11-18

---

## Executive Summary

F048 implements a comprehensive tier-based feature access control system for PodForger. The system enforces feature gates, quota limits, and provides upgrade/downgrade flows based on user subscription tiers.

### Key Capabilities

- **Three-tier system** (Free, Pro, Creator placeholder) with configurable limits
- **Feature gates** for Pro-only features (Public Publishing, Analytics, YouTube, RSS)
- **Quota enforcement** (max podcasts, max episode duration, monthly minutes)
- **Graceful degradation** on downgrade with read-only access to excess resources
- **Immediate tier access** on upgrade with Stripe proration
- **A la carte minute integration** allowing Free users to exceed episode duration limits
- **Admin tier management** for beta testing and subscription extensions
- **Future-proof architecture** supporting easy addition of new tiers

---

## Business Requirements

### Tier Structure

**Free Tier**:
- **Price**: $0/month
- **Monthly Minutes**: 30 minutes (configurable)
- **Max Podcasts**: Configurable (system default: 3)
- **Max Episode Duration**: 15 minutes
- **Retention**: 60 days
- **Public Publishing**: ❌ Private only
- **Analytics**: ❌
- **YouTube Integration**: ❌
- **RSS Feeds**: ❌

**Pro Tier**:
- **Price**: $10/month (configurable)
- **Monthly Minutes**: 240 minutes (configurable) - enables one 60min episode per week
- **Max Podcasts**: Unlimited
- **Max Episode Duration**: 60 minutes
- **Retention**: 1 year
- **Public Publishing**: ✅
- **Analytics**: ✅
- **YouTube Integration**: ✅
- **RSS Feeds**: ✅

**Creator Tier** (Placeholder):
- **Status**: TBD (future release)
- **Purpose**: Reserved for future premium tier
- **Implementation**: Seeded in database, no feature gates yet

### Configurable Parameters

All tier limits stored in `tier_configurations` table:
- `monthly_minutes_quota` - Monthly audio generation allowance
- `max_podcasts` - Maximum number of podcasts (NULL = unlimited)
- `max_episode_duration_minutes` - Maximum single episode length
- `retention_days` - Episode retention period
- `can_publish_publicly` - Public library access
- `has_analytics` - Analytics dashboard access
- `has_youtube_integration` - YouTube auto-upload
- `has_rss_feeds` - RSS feed generation

---

## Feature Gate Architecture

### Gated Features

1. **Public Publishing** (Pro only)
   - Free users: All episodes are private
   - Pro users: Can publish episodes to public library
   - Downgrade behavior: Auto-unpublish all episodes

2. **Analytics** (Pro only)
   - Free users: No access to analytics dashboard
   - Pro users: Full analytics (listens, subscribers, engagement)
   - Downgrade behavior: Analytics page becomes inaccessible

3. **YouTube Integration** (Pro only)
   - Free users: No YouTube auto-upload
   - Pro users: Episodes can be auto-uploaded to YouTube
   - Downgrade behavior: Future YouTube uploads disabled

4. **RSS Feeds** (Pro only)
   - Free users: No RSS feed generation
   - Pro users: Podcast RSS feeds for Apple Podcasts, Spotify, etc.
   - Downgrade behavior: RSS feeds become inactive

5. **Max Podcasts** (Configurable)
   - Free users: Limited to configured maximum (default: 3)
   - Pro users: Unlimited podcasts
   - Downgrade behavior: Excess podcasts become read-only

6. **Max Episode Duration** (Tier-based)
   - Free users: 15 minutes max (unless using a la carte minutes)
   - Pro users: 60 minutes max
   - Downgrade behavior: Can't generate new >15min episodes

---

## A La Carte Minutes Integration

### Business Rules

1. **Purchase Availability**: All tiers (Free and Pro) can purchase a la carte minutes
2. **Episode Duration Override**: A la carte minutes allow exceeding max episode duration
   - Free user with a la carte minutes: Can generate 60min episode
   - Consumption order: Monthly quota first, then a la carte minutes
3. **Podcast Limit Enforcement**: A la carte minutes do NOT override max podcasts limit
   - Free user with a la carte minutes: Still limited to configured max podcasts
4. **Expiration**: A la carte minutes expire 12 months after purchase (from F047)

### Example Scenarios

**Scenario 1: Free user generates 60min episode**
- User state: Free tier (30 min/month quota), purchased 100 a la carte minutes
- Action: Generate 60min episode
- Validation: ✅ Allowed (uses monthly quota + a la carte)
- Consumption: 30 min from quota, 30 min from a la carte
- Result: Quota depleted, 70 a la carte minutes remaining

**Scenario 2: Free user tries to create 4th podcast**
- User state: Free tier (max 3 podcasts), has 100 a la carte minutes
- Action: Create 4th podcast
- Validation: ❌ Blocked by max podcasts limit
- Result: Upgrade prompt shown (a la carte doesn't override podcast limit)

---

## Upgrade/Downgrade Flows

### Upgrade Flow (Free → Pro)

```
User clicks "Upgrade to Pro"
  ↓
Stripe Checkout (from F047)
  ↓
Payment successful → Webhook: customer.subscription.created
  ↓
Backend updates user's subscription status
  ↓
Tier determination: User now has active Pro subscription → Tier = Pro
  ↓
✅ IMMEDIATE ACCESS to Pro features:
  - Can publish episodes publicly
  - Can generate 60min episodes
  - Can create unlimited podcasts
  - Analytics dashboard unlocked
  - YouTube integration available
  - RSS feeds active
```

**Timeline**: Immediate (no waiting for next billing cycle)
**Proration**: Handled by Stripe (from F047)

### Downgrade Flow (Pro → Free)

```
User clicks "Downgrade to Free"
  ↓
Confirmation Dialog:
  "You will retain Pro access until [period_end_date].
   After that:
   - Published episodes will be unpublished
   - Podcasts beyond limit will become read-only
   - Analytics will be disabled
   - YouTube integration will stop
   - RSS feeds will be deactivated
   No refund will be issued."
  ↓
User confirms → Backend: subscription.cancel_at_period_end = true
  ↓
Webhook: customer.subscription.deleted (at period end)
  ↓
Backend executes downgrade side effects:
  1. Unpublish all episodes (set is_public = false)
  2. Determine excess podcasts (user has 5, limit is 3)
  3. Mark 2 oldest/least-used podcasts as read_only = true
  4. User retains access to all episodes (playback only)
  ↓
Tier determination: No active subscription → Tier = Free
```

**Timeline**: Immediate cancellation scheduling, effects apply at period end
**Refund**: None (user retains Pro access until period end)
**Grace Period**: 6 months for episodes >60 days old before potential deletion (not in current scope)

### Downgrade Side Effects Detail

**Published Episodes** (Public Publishing is Pro-only):
- Action: Set `is_public = false` for all user episodes
- Result: Episodes removed from public library
- User impact: Episodes remain playable privately

**Excess Podcasts** (Max podcasts limit):
- Determination: Compare user's podcast count vs Free tier limit
- Action: Mark excess podcasts as `read_only = true`
  - Selection criteria: Oldest podcasts or least recently generated
- Result: User can:
  - ✅ View podcast details
  - ✅ Play existing episodes
  - ❌ Generate new episodes
  - ❌ Edit podcast settings
  - ❌ Create new episodes

**Episodes >15min** (Max episode duration):
- Action: None (episodes remain playable)
- Result: User can:
  - ✅ Play all existing episodes (including >15min)
  - ❌ Generate new episodes >15min (unless using a la carte minutes)

**Analytics Dashboard**:
- Action: Disable access to `/analytics` routes
- Result: Return 403 Forbidden with upgrade prompt

**YouTube Integration**:
- Action: Disable future YouTube uploads
- Result: Previously uploaded videos remain on YouTube

**RSS Feeds**:
- Action: Deactivate RSS feed endpoints
- Result: `/feeds/podcast/{id}.xml` returns 403 or inactive feed message

---

## Architecture Overview

### Component Interaction

```
┌─────────────────────────────────────────────────────────────┐
│                         Frontend (Next.js)                   │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │ Pricing Page │  │ Feature Gates│  │ Upgrade      │      │
│  │              │  │ (Conditional │  │ Prompts      │      │
│  │              │  │  Rendering)  │  │              │      │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘      │
│         │                  │                  │              │
└─────────┼──────────────────┼──────────────────┼──────────────┘
          │                  │                  │
          │ GET /tiers       │ Check tier       │ POST /upgrade
          │                  │ in each request  │
          ▼                  ▼                  ▼
┌─────────────────────────────────────────────────────────────┐
│                      Backend (FastAPI)                       │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │ Tier API     │  │ Feature Gate │  │ Downgrade    │      │
│  │ Endpoints    │  │ Middleware   │  │ Service      │      │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘      │
│         │                  │                  │              │
│         │                  │ Check on every   │              │
│         │                  │ protected route  │              │
│         ▼                  ▼                  ▼              │
│  ┌────────────────────────────────────────────────────┐     │
│  │           Tier Service                             │     │
│  │  - get_user_tier() → Derive from subscription     │     │
│  │  - check_feature_access() → Validate gates        │     │
│  │  - enforce_quota() → Max podcasts/duration        │     │
│  │  - handle_downgrade() → Execute side effects      │     │
│  └────────────────┬───────────────────────────────────┘     │
└───────────────────┼─────────────────────────────────────────┘
                    │
                    │ Database Operations
                    ▼
┌─────────────────────────────────────────────────────────────┐
│                   PostgreSQL Database                        │
│  ┌──────────────────┐  ┌──────────────────┐                │
│  │ tier_             │  │ subscriptions    │                │
│  │ configurations    │  │ (from F047)      │                │
│  │ (NEW)             │  │                  │                │
│  │                   │  │ Derive tier:     │                │
│  │ - free            │  │ active Pro sub   │                │
│  │ - pro             │  │ → tier = "pro"   │                │
│  │ - creator         │  │ no active sub    │                │
│  │                   │  │ → tier = "free"  │                │
│  └──────────────────┘  └──────────────────┘                │
│  ┌──────────────────┐  ┌──────────────────┐                │
│  │ podcasts         │  │ episodes         │                │
│  │ + read_only BOOL │  │ (is_public)      │                │
│  └──────────────────┘  └──────────────────┘                │
└─────────────────────────────────────────────────────────────┘
```

### Tier Determination Logic

```python
def get_user_tier(user_id: int) -> str:
    """
    Determine user's current tier based on active subscription.

    Logic:
    1. Query subscriptions table for user_id
    2. Find subscription with status = 'active' AND current_period_end > now()
    3. If found → return subscription.tier (e.g., "pro")
    4. If not found → return "free" (default)

    Returns:
        "free" | "pro" | "creator"
    """
    active_subscription = db.query(Subscription).filter(
        Subscription.user_id == user_id,
        Subscription.status == "active",
        Subscription.current_period_end > datetime.utcnow()
    ).first()

    if active_subscription:
        return active_subscription.tier  # "pro" or "creator"
    else:
        return "free"  # Default tier
```

### Feature Gate Checking

```python
async def check_feature_access(user_id: int, feature: str) -> bool:
    """
    Check if user has access to a specific feature.

    Args:
        user_id: User ID
        feature: Feature name (e.g., "can_publish_publicly")

    Returns:
        True if user has access, False otherwise
    """
    # 1. Get user's current tier
    user_tier = get_user_tier(user_id)

    # 2. Fetch tier configuration
    tier_config = db.query(TierConfiguration).filter(
        TierConfiguration.tier_name == user_tier
    ).first()

    # 3. Check feature access
    return getattr(tier_config, feature, False)
```

---

## Technical Decisions

### 1. Tier Storage Strategy
**Decision**: Derive tier from active subscription, not store in users table
- **Rationale**: Single source of truth, avoids sync issues between users.tier and subscriptions
- **Trade-off**: Requires join on every tier check, but mitigated by caching
- **Implementation**: TierService caches tier determination for request lifecycle

### 2. Tier Configuration Storage
**Decision**: Separate `tier_configurations` table (not in `subscription_plans`)
- **Rationale**: Clean separation of pricing (F047) from feature limits (F048)
- **Future-proofing**: Allows changing feature gates without touching billing data
- **Admin flexibility**: Tier configs can be modified without Stripe changes

### 3. Downgrade Side Effects
**Decision**: Execute side effects at period end (not immediately on cancel)
- **Rationale**: User retains Pro access until period end (no refund)
- **Implementation**: Webhook handler for `customer.subscription.deleted` event
- **User experience**: Clear communication of downgrade timeline

### 4. Excess Podcasts Handling
**Decision**: Read-only access (not deletion)
- **Rationale**: User paid for content, shouldn't lose access
- **Selection**: Oldest podcasts or least recently generated marked read-only
- **User experience**: Can view/play, can't edit/generate

### 5. A La Carte Minutes Integration
**Decision**: Allow episode duration override, NOT podcast limit override
- **Rationale**: Episode duration is consumption-based, podcast limit is structural
- **User expectation**: Paying for more minutes should enable longer episodes
- **Consistency**: Max podcasts limit enforces tier-based organizational structure

### 6. Admin Tier Management
**Decision**: Grant free Pro access, extend periods (NO custom tiers or feature overrides)
- **Rationale**: Simple, sufficient for beta testing and employee accounts
- **Implementation**: Admin can set subscription status without payment
- **Future**: Custom tiers can be added as new tier_configurations entries

---

## Database Schema Summary

**New Table**:
- `tier_configurations` - Feature limits and capabilities per tier

**Modified Tables**:
- `podcasts` - Add `read_only` BOOLEAN field for downgrade handling

**No Changes**:
- `users` - Tier derived from subscriptions (no denormalization)
- `subscriptions` (from F047) - Already has `tier` field

**Schema Details**: See `DD-F048-Database.md`

---

## API Endpoints Summary

**Public Endpoints**:
- `GET /api/v1/tiers` - List available tiers with features
- `GET /api/v1/tiers/{tier_name}` - Get tier configuration details

**Authenticated Endpoints**:
- `GET /api/v1/users/me/tier` - Get current user tier and features
- `GET /api/v1/users/me/tier/features` - List user's available features

**Admin Endpoints**:
- `POST /api/v1/admin/users/{id}/tier/grant` - Grant free Pro access
- `POST /api/v1/admin/users/{id}/subscription/extend` - Extend subscription period
- `GET /api/v1/admin/tiers` - List all tier configurations (with usage stats)

**API Details**: See `DD-F048-Backend.md`

---

## Frontend Components Summary

**Pages**:
- `/pricing` - Tier comparison page with upgrade CTA
- `/settings/subscription` - Current tier display and upgrade/downgrade

**Components**:
- `TierBadge` - Display user's current tier (Free/Pro badge)
- `PricingCard` - Tier comparison cards with features list
- `FeatureGate` - Conditional rendering based on tier access
- `UpgradePrompt` - Modal/banner when hitting tier limits
- `LockedFeature` - Display when feature is gated (with upgrade CTA)
- `DowngradeConfirmation` - Dialog explaining downgrade consequences

**Frontend Details**: See `DD-F048-Frontend.md`

---

## Success Criteria

### Functional Requirements
- ✅ Users can view available tiers and features
- ✅ Free users are blocked from Pro-only features
- ✅ Pro users have access to all gated features
- ✅ Feature gates enforced consistently (backend + frontend)
- ✅ Max podcasts limit enforced (Free: configurable, Pro: unlimited)
- ✅ Max episode duration enforced (Free: 15min, Pro: 60min, A la carte override)
- ✅ Upgrade provides immediate access to Pro features
- ✅ Downgrade executes side effects correctly (unpublish, read-only, disable features)
- ✅ A la carte minutes allow duration override (not podcast limit override)
- ✅ Admin can grant free Pro access and extend subscriptions

### Non-Functional Requirements
- ✅ **Test Coverage**: 80%+ for all tier logic
- ✅ **Performance**: Tier determination cached per request (<5ms overhead)
- ✅ **Consistency**: Feature gates enforced identically in backend and frontend
- ✅ **User Experience**: Clear upgrade prompts, downgrade warnings
- ✅ **Audit Trail**: Tier changes logged (via subscription events from F047)

### Admin Requirements
- ✅ View all tier configurations with usage statistics
- ✅ Grant free Pro access to beta testers
- ✅ Extend subscription periods for customer support cases

---

## Risk Assessment

### High Risk
- **Feature Gate Bypass**: Frontend checks without backend enforcement → security vulnerability
  - **Mitigation**: ALWAYS enforce gates in backend API, frontend is UX only

- **Tier Determination Caching**: Stale cache showing wrong tier after subscription change
  - **Mitigation**: Invalidate cache on subscription webhook events

- **Downgrade Data Loss**: User loses access to content they paid for
  - **Mitigation**: Read-only access to excess podcasts, playback for all episodes

### Medium Risk
- **A La Carte Confusion**: Users expect a la carte minutes to override all limits
  - **Mitigation**: Clear documentation, validation messages explaining limits

- **Downgrade Timing**: User confused about when downgrade effects apply
  - **Mitigation**: Confirmation dialog with exact date, email notifications

### Low Risk
- **Admin Abuse**: Admins grant free Pro to too many users
  - **Mitigation**: Audit logging, require admin approval workflow (future)

---

## Implementation Phases

### Phase 1: Database Schema (Day 1)
- Create `tier_configurations` table with Alembic migration
- Add `read_only` field to `podcasts` table
- Seed tier configurations (Free, Pro, Creator placeholder)

### Phase 2: Backend Tier Logic (Day 2)
- TierService (tier determination, feature checks)
- Feature gate decorators (`@require_tier`, `@require_feature`)
- Quota enforcement (max podcasts, max episode duration)
- Tier API endpoints

### Phase 3: Backend Downgrade Logic (Day 2-3)
- DowngradeService (execute side effects)
- Webhook integration with F047 (subscription.deleted event)
- Unpublish episodes, mark podcasts read-only

### Phase 4: Frontend Components (Day 3)
- Pricing page with tier comparison
- Feature gate components (conditional rendering)
- Upgrade prompts (modal, banner)
- Tier badge display

### Phase 5: Testing & Validation (Day 4)
- Unit tests (tier logic, feature gates)
- Integration tests (upgrade/downgrade flows)
- E2E tests (Playwright: upgrade journey, feature gate enforcement)
- Mock Stripe responses for local testing

---

## Dependencies

### Blocks
- **F049 (Usage Tracking)**: Needs tier determination to enforce monthly minute quotas
- **F025 (Publishing Control)**: Needs `can_publish_publicly` feature gate

### Blocked By
- **F047 (Stripe Integration)**: Must be complete for subscription management
  - Status: Final stages of development ✅

### External Dependencies
- None (F048 is self-contained within billing/tier infrastructure)

---

## Rollback Procedures

### If F048 Deployment Fails in Production

**Scenario 1: Database Migration Fails**
```bash
# Rollback migration
alembic downgrade -1

# Verify rollback
psql -c "SELECT * FROM alembic_version;"
```

**Scenario 2: Feature Gates Blocking Legitimate Access**
- **Symptoms**: Pro users can't access Pro features, Free users incorrectly blocked
- **Action**: Disable feature gate middleware, revert to permissive access
- **Recovery**: Fix tier determination logic, redeploy, re-enable gates

**Scenario 3: Downgrade Side Effects Too Aggressive**
- **Symptoms**: Users complaining about lost access to content
- **Action**: Revert `read_only` flags on podcasts, re-publish episodes
- **Recovery**: Review downgrade logic, implement softer degradation

**Scenario 4: Tier Determination Logic Broken**
- **Symptoms**: All users showing as Free tier (or wrong tier)
- **Action**: Revert to previous deployment
- **Recovery**: Fix subscription query logic, add caching layer

---

## Testing Strategy

### Unit Tests (80% of tests)
- TierService: `get_user_tier()`, `check_feature_access()`, `enforce_quota()`
- Feature gate decorators: `@require_tier`, `@require_feature`
- DowngradeService: `unpublish_episodes()`, `mark_podcasts_readonly()`
- Mock subscriptions table responses

### Integration Tests (15% of tests)
- Upgrade flow: Free user subscribes → tier updates → feature access granted
- Downgrade flow: Pro user cancels → period ends → side effects execute
- Feature gate enforcement: API calls with different tiers
- A la carte minutes: Free user with a la carte generates 60min episode

### E2E Tests (5% of tests - Playwright)
- User journey: View pricing → upgrade → access Pro feature
- User journey: Hit tier limit → upgrade prompt → upgrade
- User journey: Downgrade → confirmation → period ends → features disabled

### Mock Stripe Testing
- Mock webhook responses for `customer.subscription.created`, `customer.subscription.deleted`
- Mock Stripe Checkout success/failure
- Test tier determination without Stripe account

---

## Related Documents

- **DD-F048-Database.md** - Detailed schema, migrations, tier_configurations table
- **DD-F048-Backend.md** - Feature gates, tier services, API specs
- **DD-F048-Frontend.md** - Pricing page, components, user flows
- **F048-Agent-Prompts.md** - AI agent prompts for implementation
- **DD-F047-Overview.md** - Stripe integration (subscription management)
- **docs/db_datamodel.md** - Update with tier_configurations table (in same commit as migration)
- **docs/project_roadmap.md** - Update F048 status after design completion

---

## Open Questions

None - all design decisions finalized based on user requirements.

---

**Document Version**: 1.0
**Last Updated**: 2025-11-18
**Review Status**: Pending User Approval
**Next Steps**: Create detailed design documents (Database, Backend, Frontend) and agent prompts
