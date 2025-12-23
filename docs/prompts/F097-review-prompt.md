# F097 Code Review Prompt

**Feature**: Episode Completion Notifications
**Workflow**: Workflow B - Fast Track
**Design Document**: `docs/design/DD-F097-Episode-Notifications.md`

---

## Overview

You are reviewing the implementation of F097: Episode Completion Notifications. This feature:
1. Creates in-app notifications when episodes complete (all users)
2. Sends email notifications to paid subscribers (with preference enabled)
3. Enforces rate limiting on emails
4. Greys out email toggles for free users in frontend

---

## Review Scope

### Backend Files to Review
- `database/seed/020_f097_episode_notification_config.sql` (NEW)
- `backend/app/services/episode_notification_service.py` (NEW)
- `backend/app/services/brevo_email_service.py` (MODIFIED)
- `backend/app/tasks/audio_tasks.py` (MODIFIED)
- `backend/tests/unit/services/test_episode_notification_service.py` (NEW)
- `backend/tests/integration/services/test_episode_notification_integration.py` (NEW)

### Frontend Files to Review
- `frontend/app/(dashboard)/dashboard/settings/page.tsx` (MODIFIED)
- `frontend/tests/unit/components/settings/NotificationRow.test.tsx` (NEW/MODIFIED)
- `frontend/tests/e2e/specs/episode-notifications.spec.ts` (NEW)

---

## Review Checklist

### 1. Seed Data Verification (CRITICAL)

- [ ] Seed file exists: `database/seed/020_f097_episode_notification_config.sql`
- [ ] Seed file is idempotent (uses `ON CONFLICT DO UPDATE`)
- [ ] Config key matches: `episode_complete_email_daily_limit`
- [ ] Module is: `notifications`
- [ ] Value type is: `integer`
- [ ] Default value is: `5`

```sql
-- Expected content:
INSERT INTO podforger_config (module, config_key, config_value, value_type, description, is_editable)
VALUES
  ('notifications', 'episode_complete_email_daily_limit', '5', 'integer', ...)
ON CONFLICT (module, config_key) DO UPDATE ...
```

**Auto-Fail if**:
- ❌ Seed file missing
- ❌ Not idempotent (no ON CONFLICT)
- ❌ Wrong module/key names

---

### 2. EpisodeNotificationService Review (CRITICAL)

**File**: `backend/app/services/episode_notification_service.py`

#### 2.1 Service Structure
- [ ] Class accepts `db: AsyncSession` in constructor
- [ ] Uses dependency injection for sub-services (notification, brevo, tier)
- [ ] Main method is `notify_episode_completed()`
- [ ] Returns dict with keys: `notification_created`, `email_sent`, `email_skipped_reason`

#### 2.2 Notification Logic
- [ ] In-app notification ALWAYS created (regardless of tier/preference)
- [ ] In-app notification created BEFORE email logic
- [ ] Uses `UserNotificationService.create_episode_completed_notification()`

#### 2.3 Email Eligibility Logic (Order Matters!)
- [ ] Step 1: Check tier (free users exit early with reason)
- [ ] Step 2: Check preference `email_on_episode_complete` (disabled exits early)
- [ ] Step 3: Check rate limit (at limit exits early)
- [ ] Step 4: Send email only if all checks pass

```python
# Expected flow:
tier = await self.tier_service.get_user_tier(user_id)
if tier == "free":
    return {"email_skipped_reason": "free_tier", ...}

if not user.preferences.email_on_episode_complete:
    return {"email_skipped_reason": "preference_disabled", ...}

if emails_sent_today >= daily_limit:
    return {"email_skipped_reason": "rate_limited", ...}

# Only then send email
```

#### 2.4 Rate Limit Implementation
- [ ] Reads limit from `podforger_config` table
- [ ] Counts emails from `email_verification_events` table
- [ ] Filters by `event_type = 'episode_completed_email_sent'`
- [ ] Filters by `created_date >= today`
- [ ] Has default fallback (5) if config missing

**Auto-Fail if**:
- ❌ In-app notification conditional (should always create)
- ❌ Email sent without tier check
- ❌ Rate limit hardcoded instead of from config
- ❌ Wrong event type for counting

---

### 3. Brevo Email Service Review (HIGH)

**File**: `backend/app/services/brevo_email_service.py`

#### 3.1 Method Signature
- [ ] Method name: `send_episode_completed_email`
- [ ] Parameters: `user_id`, `to_email`, `first_name`, `podcast_title`, `episode_title`, `episode_id`, `db`
- [ ] Returns: `bool`

#### 3.2 Email Template
- [ ] HTML is properly formatted
- [ ] Inputs are HTML-escaped (`html.escape()`)
- [ ] Contains episode title in subject
- [ ] Contains "Listen Now" CTA button
- [ ] Contains link to episode (correct URL format)
- [ ] Contains link to manage preferences
- [ ] Uses consistent branding (PodForger colors)

#### 3.3 Event Tracking
- [ ] Calls `_send_email()` with `event_type="episode_completed_email_sent"`
- [ ] Event type matches what rate limiter counts

**Auto-Fail if**:
- ❌ No HTML escaping (XSS vulnerability)
- ❌ Wrong event type (breaks rate limiting)
- ❌ Missing CTA button

---

### 4. Audio Tasks Integration Review (CRITICAL)

**File**: `backend/app/tasks/audio_tasks.py`

#### 4.1 Hook Location
- [ ] Notification code placed AFTER `transition_state(COMPLETED)`
- [ ] Notification code placed in `execute_full_audio_pipeline()` function

#### 4.2 Error Handling
- [ ] Entire notification block wrapped in try/except
- [ ] Exception does NOT propagate (doesn't fail audio task)
- [ ] Error is logged with episode_id

```python
# Expected pattern:
try:
    # notification logic
except Exception as e:
    logger.error("Failed to send notification", episode_id=episode_id, error=str(e))
    # NO re-raise
```

#### 4.3 Data Fetching
- [ ] Episode fetched with podcast relationship (needs `user_id`)
- [ ] Uses `selectinload(Episode.podcast)` for eager loading
- [ ] Null check before accessing `episode.podcast`

**Auto-Fail if**:
- ❌ No try/except (notification failure kills audio task)
- ❌ Exception re-raised
- ❌ N+1 query (podcast fetched separately)

---

### 5. Frontend Review (HIGH)

**File**: `frontend/app/(dashboard)/dashboard/settings/page.tsx`

#### 5.1 Hook Usage
- [ ] `useUserTier` imported from correct path
- [ ] `isFree` destructured from hook
- [ ] `tierLoading` added to `isLoading` calculation

#### 5.2 NotificationRow Component
- [ ] `proFeature` prop added to interface
- [ ] PRO badge rendered when `proFeature` is true
- [ ] Opacity reduced when `proFeature` is true
- [ ] Cursor set to `not-allowed` when `proFeature` is true

#### 5.3 Email Toggle Implementation
- [ ] All email toggles have `proFeature={isFree}`
- [ ] All email toggles have `disabled={... || isFree}`
- [ ] All email toggles have `checked={!isFree && (preference ?? default)}`
- [ ] Description text changes for free users
- [ ] Marketing toggle does NOT have proFeature (available to all)

**Auto-Fail if**:
- ❌ Marketing toggle disabled for free users
- ❌ Missing PRO badge
- ❌ Toggle enabled but preference ignored for free users

---

### 6. Test Coverage Review (HIGH)

#### 6.1 Backend Unit Tests
- [ ] Test file exists: `test_episode_notification_service.py`
- [ ] Test: In-app notification always created
- [ ] Test: Email sent for paid user with preference enabled
- [ ] Test: No email for free user
- [ ] Test: No email when preference disabled
- [ ] Test: Email sent under rate limit
- [ ] Test: Email blocked at rate limit
- [ ] Test: Default config value when missing
- [ ] Test: Graceful handling of email failure

#### 6.2 Backend Integration Tests
- [ ] Test file exists: `test_episode_notification_integration.py`
- [ ] Test: Full flow with real database
- [ ] Test: Rate limit tracking persists

#### 6.3 Frontend Tests
- [ ] Unit tests for NotificationRow with proFeature
- [ ] E2E test for free user (toggle disabled)
- [ ] E2E test for pro user (toggle enabled)

#### 6.4 Coverage
- [ ] Backend coverage >= 85% for new code
- [ ] All tests passing

**Auto-Fail if**:
- ❌ Test coverage < 85%
- ❌ Any tests failing
- ❌ Missing tests for tier check

---

### 7. Security Review (HIGH)

- [ ] HTML escaping in email template
- [ ] User ID from authenticated context (not user input)
- [ ] Rate limiting prevents abuse
- [ ] Tier check cannot be bypassed
- [ ] No hardcoded secrets

---

### 8. Performance Review (MEDIUM)

- [ ] No N+1 queries
- [ ] Rate limit check uses indexed query
- [ ] Email sending is async (doesn't block response)

---

## Severity Levels

### CRITICAL (Must Fix)
- Missing try/except in audio tasks (blocks episode completion)
- No tier check (free users get emails)
- No HTML escaping (XSS vulnerability)
- Test coverage < 85%

### HIGH (Should Fix)
- Wrong event type (breaks rate limiting)
- Missing PRO badge in frontend
- Rate limit hardcoded
- Missing integration tests

### MEDIUM (Should Fix, Can Defer)
- Email template styling issues
- Missing edge case tests
- Code style inconsistencies

### LOW (Nice to Have)
- Refactoring suggestions
- Additional logging
- Documentation improvements

---

## Review Decision

**PASS Criteria**: ZERO CRITICAL + ZERO HIGH issues

**FAIL Criteria**: Any CRITICAL or unresolved HIGH issue

---

## Review Report Template

Generate report: `docs/reports/F097-code-review-report.md`

```markdown
# F097 Code Review Report

**Feature**: Episode Completion Notifications
**Reviewer**: AI Code Reviewer Agent
**Date**: YYYY-MM-DD
**Decision**: PASS / FAIL

## Summary

[1-2 paragraphs summarizing the implementation quality]

## Files Reviewed

| File | Status | Notes |
|------|--------|-------|
| seed file | ✅/❌ | |
| notification service | ✅/❌ | |
| brevo service | ✅/❌ | |
| audio tasks | ✅/❌ | |
| settings page | ✅/❌ | |
| unit tests | ✅/❌ | |
| integration tests | ✅/❌ | |
| e2e tests | ✅/❌ | |

## Issues Found

### CRITICAL
- [List or "None"]

### HIGH
- [List or "None"]

### MEDIUM
- [List]

### LOW
- [List]

## Test Results

- Unit Tests: X/Y passed
- Integration Tests: X/Y passed
- E2E Tests: X/Y passed
- Coverage: XX%

## Verification

- [ ] In-app notification works
- [ ] Email sent for pro user
- [ ] No email for free user
- [ ] Rate limiting works
- [ ] Frontend toggle disabled for free users

## Recommendation

[APPROVE for merge / REJECT with required fixes]
```

---

**Document End**
