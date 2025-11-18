# DD-F049-Overview: Usage Tracking and Quota Enforcement

**Feature**: F049: Usage Tracking and Quota Enforcement
**Status**: Design Phase
**Priority**: Pre-Launch Critical (Task 9/10)
**Estimated Effort**: 2-3 days
**Dependencies**: F047 (Stripe Integration), F048 (Tier Implementation)
**Version**: 1.0
**Created**: 2025-11-18

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Business Requirements](#2-business-requirements)
3. [Architecture Overview](#3-architecture-overview)
4. [Technical Decisions](#4-technical-decisions)
5. [Integration Points](#5-integration-points)
6. [Success Criteria](#6-success-criteria)
7. [Risk Assessment](#7-risk-assessment)
8. [Rollback Procedures](#8-rollback-procedures)

---

## 1. Executive Summary

### 1.1 Purpose

F049 implements comprehensive usage tracking and quota enforcement to prevent revenue loss from unlimited audio generation while ensuring cost predictability for users. This feature is **critical for launch** as it directly impacts profitability and prevents abuse.

### 1.2 Key Capabilities

**Usage Tracking**:
- Track monthly minute consumption per billing cycle
- Track a la carte minute purchases with 12-month expiration
- Record consumption when TTS completes (not episode start)
- Support FIFO consumption order (monthly quota first, then oldest a la carte)

**Quota Enforcement**:
- Pre-check before episode creation (user-facing validation)
- Final check before TTS generation (fail-safe)
- Enforce max episode duration unless user has a la carte minutes
- Single episode generation limit per user (prevent concurrent bypass)

**Notifications & Alerts**:
- In-app notification at 80% quota threshold
- Email + in-app blocking at 100% quota threshold
- A la carte expiration warnings (7 days before, max 1 per week per user)
- Admin alerts for potential abuse (configurable thresholds)

**Admin Tools**:
- Manual minute grants (bonus minutes, compensation)
- Usage analytics dashboard (top consumers, abuse detection)
- Abuse detection with configurable thresholds

### 1.3 Business Impact

| Metric | Current (Without F049) | After F049 |
|--------|------------------------|------------|
| **Revenue Leakage** | Unlimited generation risk | $0 (quota enforced) |
| **TTS Costs** | Unpredictable | Predictable (~$0.02/min) |
| **Customer Confidence** | Low (no billing clarity) | High (clear quotas) |
| **Launch Readiness** | Blocked | Unblocked |

**ROI**: Implementing F049 prevents ~$300-500/month in TTS cost overruns (estimate based on 50 active Pro users generating 2x quota without enforcement).

---

## 2. Business Requirements

### 2.1 Quota Tracking

**Monthly Quota**:
- Free tier: Configurable (default 30 min/month)
- Pro tier: Configurable (default 240 min/month)
- Reset on billing cycle start (anniversary billing, not calendar month)
- Granted automatically via Stripe webhook (`invoice.payment_succeeded`)

**A La Carte Minutes**:
- Purchased at configurable price (default $0.50/min, 10 min minimum)
- Expire 12 months after purchase
- Rollover between billing cycles
- Override tier max episode duration limit (e.g., Free user with a la carte can generate 30-min episode)

**Consumption Order (FIFO)**:
1. Use monthly quota first
2. If monthly exhausted, use oldest a la carte purchase
3. If all exhausted, block generation with upgrade prompt

### 2.2 Quota Enforcement Points

**Enforcement Point 1: Episode Creation (Pre-Check)**:
- User clicks "Generate Episode" button
- Frontend calls `GET /api/v1/episodes/quota-check?duration={requested_minutes}`
- Backend calculates:
  - User's tier and current billing period
  - Monthly quota used this period
  - A la carte balance
  - Total available minutes
- Returns:
  ```json
  {
    "allowed": true,
    "will_use_alacarte": false,
    "remaining_monthly_minutes": 120,
    "remaining_alacarte_minutes": 0,
    "reason": null
  }
  ```
- If `allowed: false`, show error with upgrade prompt

**Enforcement Point 2: TTS Generation (Fail-Safe)**:
- Episode passes all validation checks
- Backend about to submit TTS job
- Re-check quota (prevent concurrent bypass)
- If quota exhausted (race condition), mark episode as `failed` with reason `QUOTA_EXCEEDED`
- Send notification to user

**Single Episode Generation Limit**:
- User can only have ONE episode in `processing` status at a time
- Prevents concurrent generation bypass (user with 5 min left starts 3 episodes simultaneously)
- Enforced at episode creation time
- Check: `SELECT COUNT(*) FROM episodes WHERE user_id = ? AND status = 'processing'`
- If count >= 1, return `403 QUOTA_EXCEEDED: "You can only generate one episode at a time"`

### 2.3 Upgrade/Downgrade Handling

**Upgrade (Free → Pro)**:
- Grant full Pro quota immediately (240 min)
- Reset billing period from upgrade date (new anniversary)
- Webhook: `customer.subscription.updated` or `customer.subscription.created`
- Create `usage_records` entry: `record_type='monthly_quota'`, `minutes=240`

**Downgrade (Pro → Free)**:
- User keeps remaining Pro minutes until current period ends (graceful)
- On period end (`customer.subscription.deleted` webhook):
  - Create Free subscription record
  - Grant Free quota (30 min)
  - Reset billing period to calendar month
  - Execute downgrade side effects (from F048: mark excess podcasts read-only)

### 2.4 Notifications & Alerts

**80% Quota Threshold (Warning)**:
- Trigger: User reaches 80% of monthly quota
- Action: In-app toast notification (no email)
- Message: "You've used 80% of your monthly minutes (24/30 min). Upgrade to Pro for more."
- Frequency: Once per billing cycle

**100% Quota Threshold (Blocking)**:
- Trigger: User exhausts all quota (monthly + a la carte)
- Action: Email + in-app blocking modal
- Email subject: "You've reached your monthly audio limit"
- Modal: Show upgrade prompt with clear pricing
- Frequency: Email on first exhaustion, modal on every generation attempt

**A La Carte Expiration Warning**:
- Trigger: 7 days before a la carte minutes expire
- Action: Email notification
- Email subject: "Reminder: 60 minutes expiring in 7 days"
- Frequency: Max 1 email per week per user (batch multiple expirations)
- Implementation:
  - Daily cron job checks `usage_records` table
  - `WHERE record_type='purchase' AND expires_at BETWEEN NOW() AND NOW() + INTERVAL 7 DAYS`
  - Group by user_id, send single email with all expiring batches
  - Track last sent timestamp to enforce 1-per-week limit

**Admin Abuse Alerts**:
- Trigger: Configurable thresholds (e.g., user generates 50 episodes in 1 hour)
- Action: Email to admin with user details and usage summary
- Configuration: Admin settings table with threshold values
- Example thresholds:
  - `max_episodes_per_hour`: 10
  - `max_minutes_per_day`: 1000
  - `quota_exceeded_count_threshold`: 5 (user hits quota limit 5+ times in 30 days)

### 2.5 Admin Tools

**Manual Minute Grants**:
- Use case: Compensation for service issues, beta tester rewards
- Endpoint: `POST /api/v1/admin/users/{user_id}/grant-minutes`
- Request:
  ```json
  {
    "minutes": 60,
    "reason": "Compensation for TTS downtime on 2025-11-15",
    "expires_at": null  // null = monthly quota (no expiration), or ISO timestamp for a la carte
  }
  ```
- Creates `usage_records` entry with `record_type='manual_grant'`

**Usage Analytics Dashboard**:
- Top 10 users by consumption this month
- Average minutes used per tier
- Quota exhaustion rate (% of users hitting 100%)
- A la carte purchase conversion rate
- Total TTS cost this month (estimate: sum of all consumption * $0.02/min)

**Abuse Detection Dashboard**:
- Users who hit quota 3+ times in 30 days
- Users with unusually high generation rate (>10 episodes/hour)
- Users with high failure rate (>50% failed episodes)
- Automated flagging with manual review workflow

---

## 3. Architecture Overview

### 3.1 System Components

```
┌─────────────────────────────────────────────────────────────┐
│                    Frontend (Next.js)                        │
│  ┌────────────────────────────────────────────────────┐     │
│  │ QuotaWarning Banner (80% threshold)                │     │
│  │ QuotaExhausted Modal (100% threshold)              │     │
│  │ Episode Generation Flow with Quota Pre-Check       │     │
│  └────────────────────────────────────────────────────┘     │
└─────────────────────────────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│                 API Layer (FastAPI)                          │
│  ┌────────────────────────────────────────────────────┐     │
│  │ GET /api/v1/episodes/quota-check                   │     │
│  │ POST /api/v1/episodes (with quota enforcement)     │     │
│  │ GET /api/v1/users/me/usage                         │     │
│  │ POST /api/v1/admin/users/{id}/grant-minutes        │     │
│  │ GET /api/v1/admin/usage/analytics                  │     │
│  └────────────────────────────────────────────────────┘     │
└─────────────────────────────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│                 Service Layer (Python)                       │
│  ┌────────────────┐  ┌────────────────┐  ┌───────────────┐ │
│  │ UsageService   │  │NotificationSvc │  │ AbuseService  │ │
│  │ - track_usage()│  │ - send_80%()   │  │ - detect()    │ │
│  │ - check_quota()│  │ - send_100%()  │  │ - flag_user() │ │
│  │ - get_balance()│  │ - send_expire()│  │ - alert_admin│ │
│  └────────────────┘  └────────────────┘  └───────────────┘ │
└─────────────────────────────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│                   Database Layer                             │
│  ┌────────────────────────────────────────────────────┐     │
│  │ usage_records (from F047)                          │     │
│  │ - usage_record_id, user_id, invoice_id            │     │
│  │ - record_type: 'purchase', 'consumption',         │     │
│  │   'monthly_quota', 'expired', 'manual_grant'      │     │
│  │ - minutes: +positive (grant), -negative (consume) │     │
│  │ - expires_at: NULL (monthly), timestamp (a la     │     │
│  │   carte)                                           │     │
│  │ - episode_id: reference for consumption tracking  │     │
│  └────────────────────────────────────────────────────┘     │
└─────────────────────────────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│              External Services                               │
│  ┌────────────┐  ┌────────────┐  ┌────────────────────┐    │
│  │ Stripe     │  │ Email      │  │ TTS Service        │    │
│  │ Webhooks   │  │ (SendGrid) │  │ (DD-16 Async Jobs) │    │
│  └────────────┘  └────────────┘  └────────────────────┘    │
└─────────────────────────────────────────────────────────────┘
```

### 3.2 Data Flow

**Episode Generation Flow with Quota Enforcement**:

```
1. User clicks "Generate Episode" (requested_duration = 30 min)
          │
          ▼
2. Frontend: GET /api/v1/episodes/quota-check?duration=30
          │
          ▼
3. UsageService.check_quota(user_id, 30)
          │
          ├─── Calculate monthly quota used this period
          │    SELECT SUM(minutes) FROM usage_records
          │    WHERE user_id = ? AND record_type = 'consumption'
          │    AND created_at BETWEEN current_period_start AND current_period_end
          │
          ├─── Calculate a la carte balance
          │    SELECT SUM(minutes) FROM usage_records
          │    WHERE user_id = ? AND record_type IN ('purchase', 'manual_grant')
          │    AND expires_at > NOW() AND minutes > 0
          │
          ├─── Calculate total available = (monthly_quota - monthly_used) + alacarte_balance
          │
          └─── Decision:
               - If total_available >= 30 → ALLOW
               - Else → DENY with reason
          │
          ▼
4. Frontend receives response:
   {"allowed": true, "remaining_monthly_minutes": 210, "remaining_alacarte_minutes": 0}
          │
          ▼
5. User confirms generation → POST /api/v1/episodes
          │
          ▼
6. Backend: Check single episode generation limit
   SELECT COUNT(*) FROM episodes WHERE user_id = ? AND status = 'processing'
          │
          ├─── If count >= 1 → DENY (403 QUOTA_EXCEEDED)
          │
          └─── Else → Continue
          │
          ▼
7. Backend: Re-check quota (fail-safe)
   UsageService.check_quota(user_id, 30)
          │
          ├─── If NOT allowed → Mark episode as 'failed', send notification → END
          │
          └─── Else → Continue
          │
          ▼
8. Backend: Submit TTS job (DD-16 async pattern)
   Episode status = 'processing'
          │
          ▼
9. TTS worker processes job (30-90 seconds)
          │
          ▼
10. TTS completes → MP3 exists
          │
          ▼
11. Backend: Record consumption
    UsageService.track_consumption(user_id, episode_id, actual_duration)
          │
          ├─── Create usage_records entry:
          │    record_type='consumption'
          │    minutes=-30 (negative for consumption)
          │    episode_id=<episode_id>
          │    expires_at=NULL
          │
          └─── Check if 80% or 100% threshold crossed
               - If 80% → Send in-app notification
               - If 100% → Send email + in-app notification
          │
          ▼
12. Episode status = 'completed'
```

### 3.3 Consumption Tracking Timing

**Decision: Record consumption when TTS completes (Option B from Q&A)**

Rationale:
- User only charged for actual audio generated (not failed attempts)
- Prevents quota leakage from failed generations
- Single episode generation limit mitigates concurrent bypass risk

Alternative considered:
- Option A: Record at episode start → Rejected (users charged for failed attempts)

---

## 4. Technical Decisions

### 4.1 Database Schema

**Use Existing `usage_records` Table (from F047)**:

No new tables required. The existing `usage_records` table from F047 supports all requirements:

```sql
-- From F047 migration (already exists)
CREATE TABLE usage_records (
    usage_record_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    invoice_id UUID REFERENCES invoices(invoice_id) ON DELETE SET NULL,
    record_type VARCHAR(20) NOT NULL,  -- 'purchase', 'consumption', 'monthly_quota', 'expired', 'manual_grant'
    minutes INTEGER NOT NULL,  -- Positive for grants, negative for consumption
    expires_at TIMESTAMP,  -- NULL for monthly quota, NOW() + 12 months for purchases
    episode_id UUID REFERENCES episodes(episode_id) ON DELETE SET NULL,
    description TEXT,
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_usage_records_user_type ON usage_records(user_id, record_type);
CREATE INDEX idx_usage_records_expires_at ON usage_records(expires_at) WHERE expires_at IS NOT NULL;
CREATE INDEX idx_usage_records_episode_id ON usage_records(episode_id) WHERE episode_id IS NOT NULL;
```

**Record Types**:
- `monthly_quota`: Monthly quota grant (webhook-driven)
- `purchase`: A la carte purchase (12-month expiration)
- `consumption`: Episode generation consumption (negative minutes)
- `expired`: A la carte minutes expired (archival record)
- `manual_grant`: Admin manual grant (bonus minutes)

**Query Patterns**:

Monthly quota used this period:
```sql
SELECT SUM(minutes) AS monthly_used
FROM usage_records
WHERE user_id = ?
  AND record_type = 'consumption'
  AND created_at BETWEEN ? AND ?;  -- billing period
```

A la carte balance:
```sql
SELECT SUM(minutes) AS alacarte_balance
FROM usage_records
WHERE user_id = ?
  AND record_type IN ('purchase', 'manual_grant')
  AND (expires_at IS NULL OR expires_at > NOW())
  AND minutes > 0;
```

### 4.2 Quota Enforcement Strategy

**Dual Enforcement (Pre-Check + Fail-Safe)**:

1. **Pre-Check (User-Facing)**:
   - Endpoint: `GET /api/v1/episodes/quota-check?duration={minutes}`
   - Purpose: Provide immediate feedback before user commits
   - Performance: <100ms (cached tier config, indexed queries)
   - User experience: "You don't have enough minutes remaining (5/30 used, need 15)"

2. **Fail-Safe (Generation-Time)**:
   - Location: Before TTS job submission
   - Purpose: Prevent concurrent bypass (race conditions)
   - Failure handling: Mark episode as `failed`, send notification
   - Idempotent: Can re-run safely

3. **Single Episode Generation Limit**:
   - Check: `SELECT COUNT(*) FROM episodes WHERE user_id = ? AND status = 'processing'`
   - Enforcement: Episode creation endpoint
   - Purpose: Prevent concurrent generation bypass
   - Error: `403 QUOTA_EXCEEDED: "You can only generate one episode at a time. Please wait for your current episode to finish."`

### 4.3 Billing Cycle Integration

**Anniversary Billing (from F047)**:
- User subscribes on Jan 15 → billing cycle: Jan 15 - Feb 15
- Monthly quota granted on `invoice.payment_succeeded` webhook
- Consumption tracked within billing period (not calendar month)

**Free Tier (No Stripe Subscription)**:
- Billing cycle: Calendar month (1st to last day of month)
- Quota granted automatically on month start (cron job or first request)
- Implementation:
  ```python
  if tier == 'free':
      period_start = datetime(now.year, now.month, 1)
      period_end = (period_start + timedelta(days=32)).replace(day=1)
  else:  # Pro/Creator
      period_start = subscription.current_period_start
      period_end = subscription.current_period_end
  ```

### 4.4 A La Carte Expiration Handling

**Expiration Workflow**:
1. Daily cron job (runs at 00:00 UTC):
   - Query: `SELECT * FROM usage_records WHERE record_type IN ('purchase', 'manual_grant') AND expires_at < NOW() AND minutes > 0`
   - For each expired record:
     - Create new record: `record_type='expired'`, `minutes=-{original_minutes}`, `description='Expired purchase from {original_date}'`
     - Update original record: `minutes=0` (mark consumed)
2. Email notification (7 days before expiration):
   - Query: `SELECT * FROM usage_records WHERE record_type IN ('purchase', 'manual_grant') AND expires_at BETWEEN NOW() AND NOW() + INTERVAL 7 DAYS`
   - Group by user_id
   - Send single email per user with all expiring batches
   - Track last sent timestamp (max 1 per week)

---

## 5. Integration Points

### 5.1 F047 (Stripe Integration)

**Webhook Events**:

`invoice.payment_succeeded`:
- Grant monthly quota:
  ```python
  if subscription.tier == 'pro':
      usage_record = UsageRecord(
          user_id=subscription.user_id,
          record_type='monthly_quota',
          minutes=tier_config.monthly_minutes_quota,  # e.g., 240
          expires_at=None,
          description=f"Pro tier monthly quota ({tier_config.monthly_minutes_quota} minutes)"
      )
      db.add(usage_record)
  ```

`customer.subscription.deleted` (Downgrade):
- No action for usage tracking (user keeps remaining minutes until period ends)
- F048 handles podcast read-only side effects

### 5.2 F048 (Tier Implementation)

**Tier Configuration**:
- Monthly quota values from `tier_configurations` table
- Feature gates: No quota enforcement for preview features (none exist)

**Upgrade Handling**:
- Full quota grant on upgrade:
  ```python
  # On customer.subscription.updated (Free → Pro)
  usage_record = UsageRecord(
      user_id=user_id,
      record_type='monthly_quota',
      minutes=240,  # Pro quota
      expires_at=None,
      description="Pro tier monthly quota (upgrade)"
  )
  db.add(usage_record)
  ```

**Downgrade Handling** (from F048):
- User keeps remaining minutes until period ends (graceful)
- On period end: Grant Free quota (30 min)

### 5.3 DD-16 (Async TTS Pattern)

**Consumption Tracking Integration**:

TTS job completion webhook:
```python
# backend/app/services/tts_worker.py (or webhook handler)

async def on_tts_job_completed(job_id: UUID, episode_id: UUID, audio_url: str, duration_seconds: int):
    """Called when TTS job completes successfully."""

    # Update episode
    episode = await db.get(Episode, episode_id)
    episode.status = 'completed'
    episode.audio_url = audio_url
    episode.audio_duration_minutes = duration_seconds / 60

    # Track consumption
    usage_service = UsageService(db)
    await usage_service.track_consumption(
        user_id=episode.podcast.user_id,
        episode_id=episode_id,
        minutes=duration_seconds / 60
    )

    await db.commit()
```

---

## 6. Success Criteria

### 6.1 Functional Requirements

- ✅ Quota enforcement prevents over-consumption (verified in tests)
- ✅ Monthly quota granted on subscription payment (webhook tested)
- ✅ A la carte purchases recorded correctly (12-month expiration)
- ✅ Consumption tracked when TTS completes (not episode start)
- ✅ FIFO consumption order (monthly → oldest a la carte)
- ✅ Single episode generation limit enforced (concurrent bypass prevented)
- ✅ 80% threshold triggers in-app notification
- ✅ 100% threshold triggers email + in-app blocking
- ✅ A la carte expiration warnings sent (7 days before, max 1/week)
- ✅ Admin can grant manual minutes
- ✅ Admin usage analytics dashboard functional

### 6.2 Non-Functional Requirements

- **Performance**:
  - Quota check endpoint: <100ms (p95)
  - Consumption tracking: <200ms (p95)
  - No impact on episode generation latency

- **Scalability**:
  - Support 1000+ concurrent users
  - Handle 10,000 episodes/day
  - Database queries use proper indexes

- **Reliability**:
  - Quota enforcement fail-safe prevents leakage
  - Idempotent consumption tracking (no double-charging)
  - Graceful degradation if quota service unavailable

- **Testing**:
  - 80%+ code coverage (backend + frontend)
  - E2E tests for all quota scenarios
  - Load testing for concurrent generation

### 6.3 User Experience Requirements

- Clear error messages when quota exhausted
- Contextual upgrade prompts (e.g., "Upgrade to Pro for 240 min/month")
- Real-time quota display in dashboard
- No surprise charges (all limits communicated upfront)

---

## 7. Risk Assessment

### 7.1 Technical Risks

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| **Concurrent Bypass** | Medium | High | Single episode generation limit |
| **Race Condition (Quota Check → TTS)** | Medium | High | Fail-safe quota check before TTS |
| **Double Consumption Tracking** | Low | Medium | Idempotent tracking (check episode_id in usage_records) |
| **A La Carte Expiration Failure** | Low | Low | Manual admin intervention if cron fails |
| **Email Delivery Failure** | Medium | Low | Log all emails, retry queue |

### 7.2 Business Risks

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| **User Frustration (Quota Limits)** | High | Medium | Clear communication, generous Free tier (30 min) |
| **Churn from Quota Exhaustion** | Medium | High | In-app prompts to purchase a la carte |
| **Support Burden (Quota Questions)** | High | Low | Comprehensive FAQ, self-service analytics |
| **Abuse Detection False Positives** | Low | Medium | Manual admin review before action |

### 7.3 Compliance Risks

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| **PCI Compliance (A La Carte Purchase)** | N/A | N/A | Stripe handles payment (F047) |
| **GDPR (Usage Data)** | Low | Medium | Usage records tied to user account (deleteable) |
| **Refund Policy Compliance** | Low | Medium | Unused minutes refundable (admin tool) |

---

## 8. Rollback Procedures

### 8.1 Feature Flag

**Environment Variable**:
```bash
QUOTA_ENFORCEMENT_ENABLED=true  # Production
QUOTA_ENFORCEMENT_ENABLED=false  # Rollback
```

**Implementation**:
```python
# backend/app/core/config.py
class Settings(BaseSettings):
    QUOTA_ENFORCEMENT_ENABLED: bool = True

# backend/app/services/usage_service.py
async def check_quota(self, user_id: UUID, minutes: int):
    if not settings.QUOTA_ENFORCEMENT_ENABLED:
        # Rollback: Allow all generations
        return {"allowed": True, "reason": "Quota enforcement disabled"}

    # Normal quota enforcement logic
    ...
```

### 8.2 Rollback Scenarios

**Scenario 1: Critical Bug (Blocking All Generations)**:
1. Set `QUOTA_ENFORCEMENT_ENABLED=false` in production
2. Redeploy backend (1 min)
3. All users can generate episodes (no quota check)
4. Fix bug in staging environment
5. Test fix thoroughly
6. Re-enable quota enforcement: `QUOTA_ENFORCEMENT_ENABLED=true`
7. Redeploy with fix

**Scenario 2: Database Performance Issue (Slow Quota Queries)**:
1. Optimize queries with additional indexes:
   ```sql
   CREATE INDEX idx_usage_records_user_period ON usage_records(user_id, created_at, record_type);
   ```
2. Add caching layer (Redis) for quota balances (5-min TTL)
3. If still slow, temporarily disable fail-safe check (keep pre-check only)

**Scenario 3: Webhook Failure (Monthly Quota Not Granted)**:
1. Identify affected users: `SELECT user_id FROM subscriptions WHERE status='active' AND tier='pro' AND ...`
2. Manual quota grant:
   ```bash
   POST /api/v1/admin/users/batch-grant-quota
   {
     "user_ids": [...],
     "minutes": 240,
     "reason": "Manual grant due to webhook failure on 2025-11-18"
   }
   ```
3. Fix webhook handler bug
4. Verify webhook working in staging
5. Deploy fix

### 8.3 Data Rollback (Last Resort)

**If Usage Records Corrupted**:
1. Backup database: `pg_dump podforger > backup_pre_rollback.sql`
2. Identify corrupt records: `SELECT * FROM usage_records WHERE created_at > '2025-11-18' AND ...`
3. Delete corrupt records: `DELETE FROM usage_records WHERE usage_record_id IN (...)`
4. Restore correct state from Stripe invoice data (F047 integration)
5. Re-run webhook processing for missing quota grants

**Prevention**:
- All database operations wrapped in transactions
- Idempotent consumption tracking (check before insert)
- Daily database backups (retention: 30 days)

---

## Appendix

### A. Configuration Values

**Default Tier Quotas** (configurable in `tier_configurations` table):
```yaml
free:
  monthly_minutes_quota: 30
  max_podcasts: 3
  max_episode_duration_minutes: 15

pro:
  monthly_minutes_quota: 240
  max_podcasts: null  # unlimited
  max_episode_duration_minutes: 60
```

**A La Carte Pricing** (configurable in admin settings):
```yaml
alacarte:
  price_per_minute_cents: 50  # $0.50/min
  minimum_purchase_minutes: 10
  expiration_months: 12
```

**Notification Thresholds**:
```yaml
notifications:
  quota_warning_threshold: 0.8  # 80%
  quota_exhausted_threshold: 1.0  # 100%
  expiration_warning_days: 7
  max_expiration_emails_per_week: 1
```

**Abuse Detection Thresholds**:
```yaml
abuse_detection:
  max_episodes_per_hour: 10
  max_minutes_per_day: 1000
  quota_exceeded_count_threshold: 5  # in 30 days
```

### B. Metrics & Monitoring

**Key Metrics**:
- `quota_checks_total`: Counter (total quota checks)
- `quota_checks_denied_total`: Counter (quota denials)
- `quota_usage_minutes`: Histogram (consumption distribution)
- `alacarte_purchases_total`: Counter (purchase count)
- `alacarte_expired_minutes_total`: Counter (expired minutes)
- `quota_enforcement_latency_ms`: Histogram (quota check latency)

**Alerts**:
- `quota_denial_rate > 20%`: High denial rate (investigate tier limits)
- `quota_check_latency_p95 > 200ms`: Slow queries (add indexes)
- `alacarte_expiration_cron_failed`: Cron job failure (manual intervention)
- `concurrent_bypass_attempts_total > 10/hour`: Abuse detection

### C. Future Enhancements

**Post-Launch (Not in F049)**:
- Quota rollover for Pro users (unused minutes carry over 1 month)
- Quota sharing (family plan, team accounts)
- Quota gifting (transfer minutes to another user)
- Predictive quota warnings (ML-based: "At current rate, you'll run out in 5 days")
- Real-time quota dashboard (WebSocket updates)
- Quota analytics for users (consumption trends, peak usage times)

---

**End of DD-F049-Overview.md**

**Next Document**: DD-F049-Database.md
**Total Lines**: ~850
**Status**: Ready for Review
