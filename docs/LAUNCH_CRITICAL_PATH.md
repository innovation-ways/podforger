# PodForger Launch Critical Path

**Purpose**: Track the mandatory tasks required for revenue-generating launch
**Last Updated**: 2026-01-21
**Target Launch Date**: Ready for launch (final production setup pending)
**Current Status**: ~90% overall progress - Core features complete, security audit passed, preparing for production deployment

## Go-Live Blockers (Immediate Priorities)

| Priority | Task                       | Status       | Notes                          |
|----------|----------------------------|-------------|---------------------------------|
| 1        | **Tavily Search API**      | ✅ Complete | API registration done           |
| 2        | **Stripe Payment API**     | ✅ Complete | API registration done           |
| 3        | **Security Audit**         | ✅ Complete | Passed - integrated into CI/CD pipeline (Trivy) |
| 4        | **Backup/Recovery**        | ⏸️ Pending  | Procedures documentation needed |
| 5        | **Production Environment** | ⏸️ Pending  | Dokploy + Hetzner setup         |

## Security Audit Status

**Status**: ✅ **PASSED** (2026-01-21)

The security audit has been completed and integrated into the CI/CD pipeline:

```bash
# Security scanning commands (via Makefile)
make security           # Quick scan (dependencies only)
make security-deps      # Scan dependencies for CVEs (HIGH/CRITICAL)
make security-secrets   # Scan for leaked secrets
make security-iac       # Scan Dockerfiles for issues
make security-all       # Run all security scans
make security-report    # Generate JSON report
```

**Security Tooling**:
- **Trivy** (aquasec/trivy:latest) - Vulnerability scanning via Docker
- **Backend Tests**: Prompt injection, episode security, LLM config security
- **E2E Tests**: Security headers validation (`make e2e-security`)
- **Coverage**: 40+ prompt injection patterns, Unicode bypass detection, template injection prevention

**Audit Report**: See `docs/SECURITY_AUDIT_REPORT.md` for full findings and remediation status.

## Completed Features (F080-F096)

| Feature | Description | Status |
|---------|-------------|--------|
| F080 | Feedback system with rate limiting | ✅ Complete |
| F081 | Credit consumption priority | ✅ Complete |
| F082 | Annual subscriptions | ✅ Complete |
| F083 | Public library subscriptions | ✅ Complete |
| F084 | Minute packages (à la carte) | ✅ Complete |
| F085 | Multiple TTS provider support | ✅ Complete |
| F086 | Tavily web research integration | ✅ Complete |
| F087 | Chatterbox TTS provider | ✅ Complete |
| F088 | Integrated classification pipeline | ✅ Complete |
| F089 | Unified upgrade flow | ✅ Complete |
| F090 | TTS architecture refactor | ✅ Complete |
| F091 | Landing page enhancement with persona sections | ✅ Complete |
| F092 | User profile deletion with self-service | ✅ Complete |
| F093 | Episode segment enhancement with caster popovers | ✅ Complete |
| F094 | Usage history view in settings | ✅ Complete |
| F095 | LLM description field for AI instructions | ✅ Complete |
| F096 | Schedule timezone RTF unification (bug fix) | ✅ Complete |

## Recently Completed Features (F097-F112)

| Feature | Description | Status |
|---------|-------------|--------|
| F097 | Episode notification system | ✅ Complete |
| F098 | Podcast wizard redesign | ✅ Complete |
| F099 | Schedule calendar redesign | ✅ Complete |
| F100 | Episode detail page redesign | ✅ Complete |
| F101 | Episode publish flow | ✅ Complete |
| F103 | Article summarization with LLM | ✅ Complete |
| F104 | News segment LLM refactor | ✅ Complete |
| F105 | Caster profile picture refactor | ✅ Complete |
| F106 | Scheduled episode visibility | ✅ Complete |
| F107 | TTS providers update | ✅ Complete |
| F108 | Fish Speech TTS provider | ✅ Complete |
| F109 | Dia TTS provider | ✅ Complete |
| F110 | OpenAI-compatible LLM client | ✅ Complete |
| F111 | TTS parallelization | ✅ Complete |
| F112 | Parallel article summarization | ✅ Complete |

---

---

## 🎯 Launch Goal

**Minimum Viable PAID Product**: A working podcast platform where users can:
- ✅ Create AI-generated podcasts (with usage quotas)
- ✅ Publish episodes publicly (Pro tier only)
- ✅ Subscribe via RSS in any podcast app
- ✅ Pay monthly subscriptions with enforced limits
- ✅ Listen on mobile devices

**Revenue Model**:
- Free tier: 30 min/month (private only)
- Pro tier: $29-39/month, 500 min/month (public publishing, analytics, RSS)

---

## 📊 Progress Overview

| Status             | Count    | Description              |
|--------------------|----------|--------------------------|
| ✅ **COMPLETED**   | 11       | F080-F090 (Feedback, Credit, Subscriptions, Packages, Multi-TTS, Tavily, Chatterbox, Classification, Upgrade, TTS Refactor) |
| ✅ **COMPLETED**   | 6        | F091-F096 (Landing Page, User Deletion, Episode Segments, Usage History, LLM Description, Timezone Fix) |
| ✅ **COMPLETED**   | 15       | F097-F112 (Notifications, Wizard, Calendar, Episode Detail, Publish, LLM Refactors, TTS Providers, Parallelization) |
| ✅ **COMPLETED**   | 3        | Tavily API, Stripe API, Security Audit (Trivy integrated) |
| 🚧 **IN PROGRESS** | 2        | F024 (Mobile Responsive), F036 (RSS Feeds) |
| ⏸️ **PENDING**     | 2        | Backup/Recovery, Production Environment |
| **TOTAL**           | **~90%** | **Overall Progress** |

**Estimated Completion**: Production environment setup remaining (1 week)

---

## 🗺️ Dependency Visualization

```
Legend: ═══► Blocking dependency    ───► Recommended sequence
        [#] = Days estimated

                    ┌─────────────────────────────────────┐
                    │  F020: API Integration [5-8d] 🚧    │
                    │  STATUS: IN PROGRESS                │
                    │  Contract API design already done   │
                    └──────────────┬──────────────────────┘
                                   │
                    ═════════════════════╪══
                    │                    │                      
                    ▼                    ▼                      
        ┌───────────────────┐   ┌─────────────────┐
        │ F021: Email       │    │ F024: Mobile    │
        │ Verification [2d] │    │ Responsive [4d] │
        │ ✅ COMPLETED     │    │ ⏸️ NOT STARTED  │
        └───────────────────┘    └─────────────────┘
                    │
                    │ (Recommended: Do these in parallel)
                    │
                    ▼
        ┌─────────────────────────────────────────────────────────┐
        │         MONETIZATION TRACK (Sequential)                 │
        │                                                         │
        │  ┌──────────────────┐        ┌──────────────────┐      │
        │  │ F047: Stripe     │═══════►│ F048: Tier       │      │
        │  │ Integration [5d] │        │ Implementation   │      │
        │  │ ✅ COMPLETED    │        │ ✅ COMPLETED     │      │
        │  └──────────────────┘        └────────┬─────────┘      │
        │                                       │                │
        │                                       ▼                │
        │                              ┌──────────────────┐      │
        │                              │ F049: Usage      │      │
        │                              │ Tracking [3d]    │      │
        │                              │ ✅ COMPLETED    │      │
        │                              └──────────────────┘      │
        └─────────────────────────────────────────────────────────┘
                    │
                    │ (Recommended: Do these in parallel)
                    │
                    ▼
        ┌───────────────────────────────────────────────────────┐
        │         PUBLIC LIBRARY TRACK (Parallel OK)            │
        │                                                       │
        │  ┌──────────────────┐  ┌──────────────────┐          │
        │  │ F025: Publishing │  │ F026: Public     │          │
        │  │ Control [3d]     │  │ Library [4d]     │          │
        │  │ ✅ COMPLETED    │  │ ✅ COMPLETED     │          │
        │  └──────────────────┘  └──────────────────┘          │
        │           │                     │                     │
        │           └──────────┬──────────┘                     │
        │                      ▼                                │
        │           ┌──────────────────┐                        │
        │           │ F036: RSS Feeds  │                        │
        │           │ [3d] ⏸️          │                        │
        │           └──────────────────┘                        │
        └───────────────────────────────────────────────────────┘
                              │
                              ▼
                    ┌─────────────────┐
                    │  🚀 LAUNCH READY │
                    │  Revenue enabled │
                    └─────────────────┘
```

**Critical Path Timeline**:
- **Track 1** (API + Security): F020 → F021, F024 (5-8d + 2-4d parallel = 7-12d)
- **Track 2** (Monetization): F047 → F048 → F049 (5d + 4d + 3d = 12d sequential)
- **Track 3** (Public Library): F025, F026 → F036 (3-4d parallel + 3d = 6-7d)

**Longest path**: Track 2 (Monetization) = **12 days**
**With parallelization**: Estimated **12-15 days** + 4-7 days testing/polish = **3-4 weeks**

---

## 📋 Task Breakdown

### 🚧 F020: API Integration (IN PROGRESS)
**Priority**: CRITICAL ⚠️
**Status**: 🚧 IN PROGRESS (Contract API design complete)
**Effort**: 5-8 days
**Dependencies**: None (foundational)
**Blocks**: ALL other tasks

**Scope**:
- ✅ Authentication flow (JWT token management) - **DONE**
- ✅ Podcast creation wizard → backend API - **DONE** (5-step wizard integrated)
- ✅ Podcast list/detail pages → real data - **DONE** (95% connected)
- ✅ Episode list/detail pages → real data - **IN PROGRESS** (list done, detail placeholder)
- ✅ Audio player → real MP3 URLs - **DONE**
- ✅ Admin dashboard → CRUD operations - **DONE** (React Admin with 7+ resources)
- ⏸️ Settings page → user preferences API - **IN PROGRESS**

**Completion Criteria**:
- ✅ All 27 frontend pages fetch real backend data
- ✅ JWT authentication works end-to-end
- ✅ Users can create a podcast via wizard
- ✅ Audio player plays real generated MP3 files
- ✅ Admin dashboard manages all resources
- ✅ Episode detail page shows full episode data 

**Current Status**: ~85% complete per user feedback
**Remaining Work**: Episode detail page, final settings integration

**Next Action**:
1. Complete episode detail page with full data integration
2. Finish settings page API connections
3. Test end-to-end podcast creation → episode generation → playback flow

---

### ⏸️ F021: Email Verification Enforcement
**Priority**: HIGH 🔴
**Status**: ✅ COMPLETED
**Effort**: 1-2 days
**Dependencies**: F020 (API Integration)
**Blocks**: None (but critical for abuse prevention)

**Scope**:
- ✅ FastAPI-Users email verification (already configured per CLAUDE.md)
- Send verification email on registration
- Block unverified users from creating podcasts
- Provide "Resend verification email" functionality
- Admin interface to manually verify accounts

**Completion Criteria**:
- [ ] New registrations receive verification email within 60 seconds
- [ ] Unverified users cannot create podcasts (clear error message)
- [ ] Verified users have full access per tier
- [ ] Email templates are branded and professional
- [ ] Resend verification works reliably

**Why Mandatory**: Prevents fake accounts eating TTS/LLM costs (major expense)

**Next Action**:
1. Configure SMTP settings (Brevo free tier recommended)
2. Customize email templates
3. Add frontend blocking logic for unverified users
4. Test email delivery and verification flow

---

### ⏸️ F024: Mobile-Responsive Design Validation
**Priority**: CRITICAL ⚠️
**Status**: ⏸️ NOT STARTED
**Effort**: 3-4 days
**Dependencies**: F020 (API Integration)
**Blocks**: Launch (70%+ of podcast listening is mobile)

**Scope**:
- Test all 27 pages on mobile devices (phones and tablets)
- Fix responsive layout issues
- Optimize touch targets (minimum 44x44px)
- Test audio player on mobile browsers (iOS Safari critical)
- Verify forms work on mobile keyboards
- Performance optimization for mobile networks

**Target Devices**:
- iPhone (Safari iOS) - **CRITICAL**
- Android phones (Chrome Android)
- Tablets (iPad, Android tablets)
- Minimum screen width: 320px (iPhone SE)

**Completion Criteria**:
- [ ] All pages render correctly on iPhone SE (smallest target)
- [ ] Audio player works on iOS Safari (notorious for restrictions)
- [ ] Touch targets meet accessibility guidelines (44x44px min)
- [ ] Forms submit successfully on mobile
- [ ] No horizontal scrolling on any page
- [ ] Performance score > 80 on mobile (Lighthouse)

**Why Mandatory**: Podcast consumption is mobile-first. If mobile doesn't work, platform fails.

**Critical iOS Safari Issues**:
- Autoplay policies (audio won't autoplay without user interaction)
- Background playback restrictions
- Lock screen controls

**Next Action**:
1. Test current build on real iPhone (iOS Safari)
2. Test on Android Chrome
3. Fix audio player for iOS restrictions
4. Validate all forms on mobile keyboards
5. Run Lighthouse mobile audit

---

### ⏸️ F047: Stripe Integration
**Priority**: CRITICAL ⚠️
**Status**: ✅ COMPLETED
**Effort**: 4-5 days
**Dependencies**: F020 (API Integration)
**Blocks**: F048 (Tier Implementation), F049 (Usage Tracking)

**Scope**:
- Stripe account setup and configuration
- Stripe Checkout integration (hosted payment pages)
- Subscription creation and management
- Webhook handling for subscription events
- Payment method management (add, update, remove cards)
- Billing portal (Stripe Customer Portal)
- Invoice generation and email
- Failed payment handling and retry logic

**Stripe Products**:
- **Free Tier**: $0/month (30 min/month, private only)
- **Pro Tier**: $29-39/month (500 min/month, public publishing, analytics, RSS)

**Database Tables** (6 tables):
```sql
subscription_plans, subscriptions, payment_methods,
invoices, usage_records, stripe_webhook_events
```

**Webhook Events to Handle**:
- `customer.subscription.created` - Activate subscription
- `customer.subscription.updated` - Update status
- `customer.subscription.deleted` - Cancel subscription
- `invoice.payment_succeeded` - Payment successful
- `invoice.payment_failed` - Payment failed (alert user)
- `customer.subscription.trial_will_end` - Trial ending (3 days)

**Completion Criteria**:
- [ ] Checkout flow completes in < 60 seconds
- [ ] Webhooks processed within 30 seconds
- [ ] Failed payments handled gracefully (retry, notify user)
- [ ] Billing portal allows users to manage subscriptions
- [ ] Refunds work correctly (pro-rated)
- [ ] All webhook signatures verified (security)

**Why Mandatory**: Cannot charge users without payment processing

**Documentation**: See `docs/F047-IMPLEMENTATION-SUMMARY.md` for full specification

**Next Action**:
1. Create Stripe account (test mode)
2. Create Alembic migration for 6 billing tables
3. Implement SQLAlchemy models with tests (85%+ coverage)
4. Set up Stripe SDK configuration
5. Seed subscription plans (Free, Pro)

---

### ⏸️ F048: Subscription Tier Implementation
**Priority**: CRITICAL ⚠️
**Status**: ✅ COMPLETED
**Effort**: 3-4 days
**Dependencies**: F047 (Stripe Integration)
**Blocks**: F049 (Usage Tracking)

**Scope**:
- User tier management (free, pro, creator)
- Feature gates (decorators, middleware)
- Upgrade prompts when hitting tier limits
- Tier comparison page (`/pricing`)
- Graceful degradation on downgrade
- Admin ability to manually adjust user tiers

**Tier Configuration**:

| Feature              | Free    | Pro       |
|----------------------|---------|-----------|
| Monthly Minutes      | 30      | 500       |
| Max Podcasts         | 1       | Unlimited |
| Max Episode Duration | 15 min  | 60 min    |
| Retention            | 30 days | 1 year    |
| Public Publishing    | ❌     | ✅        |
| Analytics            | ❌     | ✅        |
| YouTube Integration  | ❌     | ✅        |
| RSS Feeds            | ❌     | ✅        |
| Price                | $0      | $29-39/mo |

**Feature Gate Examples**:

**Backend (Python)**:
```python
@router.post("/podcasts/{podcast_id}/publish")
@require_tier("pro")  # Pro tier or higher required
async def publish_episode(podcast_id: int, user: User):
    # Only Pro users can publish publicly
    pass
```

**Frontend (React)**:
```typescript
{user.tier === 'pro' ? (
  <PublishButton onClick={handlePublish} />
) : (
  <LockedFeature feature="Public Publishing" requiredTier="Pro" />
)}
```

**Completion Criteria**:
- [ ] Feature gates enforced consistently (backend + frontend)
- [ ] Upgrade prompts appear at appropriate times
- [ ] Pricing page clearly shows tier differences
- [ ] Users can upgrade/downgrade seamlessly
- [ ] Downgrade handled gracefully (over-limit items read-only)

**Why Mandatory**: Core business model - must gate Pro features to drive revenue

**Next Action**:
1. Create `tier_configurations` database table
2. Seed tier configs (Free, Pro)
3. Implement backend feature gate decorators
4. Add frontend tier checking components
5. Build `/pricing` comparison page
6. Test upgrade/downgrade flows

---

### ⏸️ F049: Usage Tracking and Quota Enforcement
**Priority**: CRITICAL ⚠️
**Status**: ⏸️ NOT STARTED
**Effort**: 2-3 days
**Dependencies**: F048 (Tier Implementation)
**Blocks**: Launch (cost control mandatory)

**Scope**:
- Track minutes generated per user per month
- Enforce quota before episode generation
- Display usage in user dashboard
- Alerts at 80%, 100% quota
- Overage handling (block or allow with charges)
- Admin dashboard for usage monitoring
- Reset quota at billing cycle renewal

**Database Schema**:
```sql
CREATE TABLE usage_records (
    user_id INTEGER,
    episode_id INTEGER,
    usage_type VARCHAR(50), -- 'episode_generation', 'extra_minutes'
    minutes_used INTEGER,
    billing_period_start DATE,
    billing_period_end DATE,
    created_at TIMESTAMP
);
```

**Usage Tracking Logic**:
```python
async def track_episode_usage(user_id: int, episode_id: int, duration_minutes: int):
    # Record usage
    usage = UsageRecord(
        user_id=user_id,
        episode_id=episode_id,
        usage_type="episode_generation",
        minutes_used=duration_minutes,
        billing_period_start=subscription.current_period_start,
        billing_period_end=subscription.current_period_end
    )
    await db.save(usage)

    # Check quota
    total_usage = await get_user_usage_for_period(user_id, period_start, period_end)
    quota = get_tier_quota(user.tier)

    if total_usage >= quota * 0.8:
        await send_quota_warning_email(user_id)  # 80% warning

    if total_usage >= quota:
        await send_quota_limit_email(user_id)  # 100% limit
```

**Quota Enforcement**:
```python
@router.post("/episodes/generate")
async def generate_episode(request: EpisodeGenerateRequest, user: User):
    # Calculate episode duration
    estimated_duration = calculate_episode_duration(request.segment_mix)

    # Check quota
    current_usage = await get_current_month_usage(user.id)
    quota = get_tier_quota(user.tier)

    if current_usage + estimated_duration > quota:
        raise HTTPException(
            status_code=402,  # Payment Required
            detail={
                "error": "quota_exceeded",
                "current_usage": current_usage,
                "quota": quota,
                "upgrade_options": ["purchase_extra_minutes", "upgrade_tier"]
            }
        )

    # Proceed with generation
    await generate_episode_task.delay(...)
```

**User Dashboard Widget**:
```
┌──────────────────────────────────────┐
│ Usage This Month                     │
├──────────────────────────────────────┤
│ [▓▓▓▓▓▓▓░░░] 120 / 150 min (80%)    │
│                                      │
│ Resets in 12 days (Dec 1)            │
│                                      │
│ [Purchase Extra Minutes]             │
└──────────────────────────────────────┘
```

**Completion Criteria**:
- [ ] Usage tracked accurately (within 1 minute)
- [ ] Quota enforced reliably (no overages without approval)
- [ ] Dashboard shows real-time usage
- [ ] Alerts sent at 80%, 100% thresholds
- [ ] Admin can view all users' usage
- [ ] Billing cycle renewal resets quota correctly

**Why Mandatory**: Without quota enforcement, costs spiral out of control (TTS/LLM are expensive)

**Next Action**:
1. Create `usage_records` database table
2. Implement usage tracking service
3. Add quota checking to episode generation endpoint
4. Build usage dashboard widget
5. Set up email alerts (80%, 100%)
6. Test quota enforcement edge cases

---

### ⏸️ F025: Public/Private Episode Publishing Control
**Priority**: CRITICAL ⚠️
**Status**: ⏸️ NOT STARTED
**Effort**: 2-3 days
**Dependencies**: F020 (API Integration), F048 (Tier Implementation)
**Blocks**: F026 (Public Library), F036 (RSS Feeds)

**Scope**:
- Add `is_public` boolean field to `episodes` table
- Pro user check before allowing public publishing
- UI toggle in episode detail page: "Publish to Community Library"
- Confirmation dialog explaining public visibility
- Ability to unpublish (make private again)
- Admin override to unpublish policy-violating content

**Business Rules**:
- Only Pro tier users can publish publicly
- Free tier users: all episodes are private
- Episodes must pass content moderation before going public (future: F040)
- Unpublishing removes from public library but doesn't delete episode

**Database Changes**:
```sql
ALTER TABLE episodes ADD COLUMN is_public BOOLEAN DEFAULT FALSE;
CREATE INDEX idx_episodes_is_public ON episodes(is_public) WHERE is_public = TRUE;
```

**Completion Criteria**:
- [ ] Pro users see "Publish to Community" button on episode pages
- [ ] Free users see upgrade prompt when attempting to publish
- [ ] Published episodes appear in public library within 1 minute
- [ ] Unpublished episodes removed from public library immediately
- [ ] Admin can unpublish any episode via admin dashboard
- [ ] Audit log tracks all publish/unpublish actions

**Why Mandatory**: Core value proposition for Pro tier - public sharing drives revenue

**Next Action**:
1. Create Alembic migration to add `is_public` column
2. Update episode API endpoints to handle publishing
3. Add "Publish" button to episode detail page (frontend)
4. Implement tier check (Pro only)
5. Add confirmation dialog
6. Test publish/unpublish flow

---

### ⏸️ F026: Public Library Browsing Page
**Priority**: CRITICAL ⚠️
**Status**: ⏸️ NOT STARTED
**Effort**: 3-4 days
**Dependencies**: F025 (Publishing Control)
**Blocks**: F036 (RSS Feeds - needs public library to exist)

**Scope**:
- New page: `/library` or `/discover`
- Grid/list view of public episodes with thumbnails
- Filter by topic/category (content areas)
- Sort options: Recent, Popular, Trending
- Pagination (20-50 episodes per page)
- Episode preview cards: title, podcast name, creator, duration, thumbnail
- Click to play episode inline or navigate to detail page

**Layout Design**:
```
┌─────────────────────────────────────────┐
│ Public Library                          │
├─────────────────────────────────────────┤
│ [Filters▼] [Sort: Recent▼]             │
├─────────────────────────────────────────┤
│ ┌───────┐  ┌───────┐  ┌───────┐        │
│ │ [img] │  │ [img] │  │ [img] │        │
│ │ Title │  │ Title │  │ Title │        │
│ │ 15min │  │ 30min │  │ 45min │        │
│ │ @user │  │ @user │  │ @user │        │
│ └───────┘  └───────┘  └───────┘        │
│                                         │
│ [Load More] or [Pagination 1 2 3...]   │
└─────────────────────────────────────────┘
```

**Completion Criteria**:
- [ ] Public library accessible without login (guest browsing)
- [ ] Filtering by topic works correctly
- [ ] Sorting reflects accurate metrics
- [ ] Performance: Load time < 2 seconds for 50 episodes
- [ ] Mobile-responsive grid (1 column mobile, 3+ columns desktop)
- [ ] Smooth scrolling and pagination

**Why Mandatory**: Core discovery mechanism - without this, public library concept doesn't exist

**SEO Considerations**:
- Server-side rendering (Next.js) for public library page
- Proper meta tags for social sharing
- Sitemap generation for public episodes

**Next Action**:
1. Create `/library` page in Next.js
2. Build episode card component
3. Implement filtering by topic
4. Add sorting options (recent, popular)
5. Add pagination
6. Test guest browsing (no auth required)

---

### ⏸️ F036: RSS Feed Generation per Podcast
**Priority**: CRITICAL ⚠️
**Status**: ⏸️ NOT STARTED
**Effort**: 2-3 days
**Dependencies**: F025 (Publishing Control)
**Blocks**: None (but MASSIVELY expands reach)

**Scope**:
- RSS feed endpoint: `GET /feeds/podcast/{podcast_id}.xml`
- Standard podcast RSS 2.0 format with iTunes tags
- Includes: podcast metadata, episodes, audio file URLs, artwork
- Updated automatically when new episode published
- Works with all major podcast apps

**RSS Feed Structure**:
```xml
<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd">
  <channel>
    <title>Podcast Title</title>
    <description>Podcast description</description>
    <language>en</language>
    <itunes:image href="https://podforger.com/cover.jpg"/>
    <itunes:category text="Technology"/>
    <itunes:author>Creator Name</itunes:author>

    <item>
      <title>Episode Title</title>
      <description>Episode description</description>
      <enclosure url="https://podforger.com/audio.mp3" type="audio/mpeg" length="15234567"/>
      <pubDate>Mon, 01 Jan 2025 12:00:00 GMT</pubDate>
      <itunes:duration>00:30:00</itunes:duration>
    </item>
  </channel>
</rss>
```

**Completion Criteria**:
- [ ] RSS feeds validate against podcast standards
- [ ] Feeds work in Apple Podcasts, Spotify, Google Podcasts
- [ ] Auto-updates when new episode published
- [ ] Proper caching (episodes don't change often)
- [ ] Supports podcast artwork and metadata
- [ ] RSS feed URL displayed prominently on podcast page

**Why Mandatory**: **GAME CHANGER** - This unlocks PodForger for users who prefer dedicated podcast apps. Expands addressable market from "web-only" to "works everywhere".

**User Value**:
- **MASSIVE**: Users can subscribe in Apple Podcasts, Spotify, Pocket Casts, Overcast, etc.
- **Viral potential**: Easy sharing ("add this RSS feed to your podcast app")
- **Platform independence**: Works offline, in cars, on smart speakers

**Technical Notes**:
- Use library for RSS generation (e.g., `feedgen` in Python)
- Cache generated feeds (invalidate on new episode)
- Set proper HTTP headers (Content-Type: application/rss+xml)
- Consider CDN caching for popular podcasts

**Next Action**:
1. Install RSS generation library (`feedgen`)
2. Create `/feeds/podcast/{id}.xml` endpoint
3. Implement RSS feed builder service
4. Add podcast artwork URL support
5. Test feeds in Apple Podcasts and Spotify
6. Add RSS feed URL to podcast detail page (frontend)

---

## 🎯 Launch Readiness Checklist

### Pre-Launch Gate (All Must Be ✅)

**Core Functionality**:
- [ ] F020: Users can create podcasts and generate episodes
- [ ] F020: Audio player works on web and mobile
- [ ] F024: All pages work on mobile (iOS Safari validated)
- [ ] F025: Pro users can publish episodes publicly
- [ ] F026: Public library browsable by all users
- [ ] F036: RSS feeds work in Apple Podcasts and Spotify

**Monetization**:
- [ ] F047: Stripe Checkout flow works end-to-end
- [ ] F047: Webhooks process subscription events correctly
- [ ] F048: Feature gates enforce Pro-only features
- [ ] F049: Usage quotas enforced (Free: 30min, Pro: 500min)
- [ ] F049: Usage dashboard shows accurate data

**Security & Abuse Prevention**:
- [ ] F021: Email verification required before podcast creation
- [ ] F049: Quota enforcement prevents cost overruns

**Testing**:
- [ ] End-to-end test: Free user → create podcast → hit quota → upgrade to Pro
- [ ] End-to-end test: Pro user → create podcast → publish publicly → appears in library
- [ ] Mobile test: iOS Safari audio playback works
- [ ] Payment test: Stripe test mode subscription completes
- [ ] RSS test: Feed validates and works in at least 2 podcast apps

**Legal & Compliance** (Not in task scope but needed):
- [ ] Terms of Service published
- [ ] Privacy Policy published
- [ ] Content Policy published (what's allowed in public library)
- [ ] Refund Policy published

**Infrastructure**:
- [ ] Production database backups configured
- [ ] Error monitoring set up (Sentry or similar)
- [ ] SMTP configured for transactional emails
- [ ] Redis configured for rate limiting
- [ ] Stripe webhook endpoint deployed and verified

---

## 📅 Suggested Timeline

### Week 1: Foundation (Days 1-7)
**Goal**: Complete API integration and security basics

- **Days 1-3**: F020 - Finish episode detail page, final API connections
- **Days 4-5**: F021 - Email verification setup and testing

**Milestone**: All pages connected, email verification works, rate limits active

---

### Week 2: Monetization (Days 8-14)
**Goal**: Payment processing and tier system operational

- **Days 8-10**: F047 - Stripe integration (database, services, checkout flow)
- **Days 11-12**: F047 - Webhook handling and testing
- **Days 13-14**: F048 - Tier implementation and feature gates

**Milestone**: Users can subscribe to Pro tier via Stripe

---

### Week 3: Public Library (Days 15-21)
**Goal**: Public sharing and RSS feeds working

- **Days 15-16**: F049 - Usage tracking and quota enforcement
- **Days 17-18**: F025 - Publishing control (Pro users only)
- **Days 19-20**: F026 - Public library page with filtering
- **Day 21**: F036 - RSS feed generation

**Milestone**: Pro users can publish, library browsable, RSS feeds live

---

### Week 4: Polish & Launch (Days 22-28)
**Goal**: Mobile validation, testing, and go-live

- **Days 22-24**: F024 - Mobile responsive validation and fixes
- **Days 25-26**: End-to-end testing (all critical paths)
- **Day 27**: Load testing and performance optimization
- **Day 28**: **🚀 LAUNCH**

**Milestone**: Platform live, accepting payments, mobile-optimized

---

## 🚨 Risk Mitigation

### High-Risk Tasks

| Task | Risk | Mitigation |
|------|------|------------|
| **F047: Stripe** | Payment failures, webhook issues | Use Stripe test mode extensively, implement retry logic, monitor webhook logs |
| **F024: Mobile** | iOS Safari audio playback | Test on real iPhone early, implement fallback controls, document known limitations |
| **F049: Usage Tracking** | Billing disputes due to inaccurate tracking | Audit trail for all usage, allow admin manual adjustments, test edge cases |
| **F020: API Integration** | Breaking changes, data inconsistencies | Contract testing, version API endpoints, comprehensive E2E tests |

### Contingency Plans

**If Week 1 slips**:
- Risk: Potential API abuse, but email verification (F021) provides basic protection

**If Week 2 slips**:
- Stripe integration is complex - add 2-3 day buffer
- Do NOT launch without payment processing

**If Week 3 slips**:
- Defer F026 (Public Library) to post-launch Week 1
- Risk: Pro users can't share publicly yet, but RSS feeds still work for private use

**If Week 4 slips**:
- Launch with known mobile issues documented
- Fix mobile issues in Week 1 post-launch
- Risk: Limited mobile usability initially

---

## 📊 Success Metrics (Post-Launch)

**Week 1 Metrics**:
- [ ] First paying customer (Pro tier)
- [ ] 10+ signups (Free tier)
- [ ] 3+ podcasts published publicly
- [ ] 1+ RSS feed subscription in external app
- [ ] Zero payment processing errors

**Month 1 Metrics**:
- [ ] 10+ paying customers
- [ ] 100+ signups
- [ ] 50+ public episodes
- [ ] 10+ RSS feed subscribers
- [ ] Free → Pro conversion rate > 5%

**Month 3 Metrics**:
- [ ] $1K MRR (Monthly Recurring Revenue)
- [ ] 500+ signups
- [ ] 200+ public episodes
- [ ] Free → Pro conversion rate > 8%
- [ ] Customer churn rate < 10%

---

## 🔄 Status Update Template

**Use this template for weekly updates**:

```markdown
## Weekly Status Update - Week [X]

**Date**: [YYYY-MM-DD]
**Week Goal**: [e.g., Complete API Integration and Email Verification]

### Completed This Week ✅
- [Task ID]: [Brief description] - [Hours spent]
- [Task ID]: [Brief description] - [Hours spent]

### In Progress 🚧
- [Task ID]: [Current status] - [% complete] - [Blockers if any]

### Upcoming Next Week ⏭️
- [Task ID]: [Brief description] - [Estimated effort]
- [Task ID]: [Brief description] - [Estimated effort]

### Risks & Issues 🚨
- [Description of risk/issue] - [Mitigation plan]

### Launch Readiness: [X/10 tasks complete] ([X]%)
**Days to Launch**: ~[X] days remaining
```

---

## 📞 Next Actions (You Are Here 👇)

### Current Status: F020 In Progress

**Immediate Next Steps**:

1. **Complete F020 remaining work** (2-3 days estimated):
   - [ ] Finish episode detail page (full data integration)
   - [ ] Complete settings page API connections
   - [ ] Test end-to-end flow: create podcast → generate episode → play audio

2. **Once F020 complete, start parallel track**:
   - [ ] F021: Email verification (1-2 days)
   - [ ] F024: Mobile validation (3-4 days)

3. **Then sequential monetization track**:
   - [ ] F047: Stripe integration (4-5 days)
   - [ ] F048: Tier implementation (3-4 days)
   - [ ] F049: Usage tracking (2-3 days)

4. **Finally public library track**:
   - [ ] F025: Publishing control (2-3 days)
   - [ ] F026: Public library (3-4 days)
   - [ ] F036: RSS feeds (2-3 days)

**Estimated time to launch readiness**: 3-4 weeks from today

---

## 📚 Related Documentation

- **Full Feature Backlog**: See `FEATURES_ROADMAP.md` for all 32 features (including post-launch)
- **Project Roadmap**: See `project_roadmap.md` for overall project status
- **Stripe Integration Details**: See `docs/F047-IMPLEMENTATION-SUMMARY.md`
- **AI Development Guidelines**: See `CLAUDE.md` for TDD requirements and quality standards
- **Database Schema**: See `docs/db_datamodel.md` for all table definitions

---

**Document Version**: 3.0
**Created**: 2025-11-18
**Updated**: 2026-01-21
**Owner**: PodForger Team
**Review Frequency**: Weekly during launch phase
