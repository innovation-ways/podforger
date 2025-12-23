# F097 - Episode Completion Notifications

**Feature ID**: F097
**Version**: 1.0
**Last Updated**: 2025-12-23
**Status**: Design
**Author**: AI Designer Agent
**Reviewer**: Human
**Workflow**: Workflow B - Fast Track (no schema changes, leveraging existing infrastructure)

---

## AI Development Strategy References

This document follows the **AI Development Strategy** (docs/AI_DEVELOPMENT_STRATEGY.md):
- **Workflow Type**: Workflow B - Fast Track (no new API endpoints, no schema changes)
- **Agent Responsible**: Task Analyzer Agent (Workflow B Phase 0)
- **Contract-First Development**: Not required - using existing notification API
- **Expected Outputs**:
  - This design document
  - New seed config in `database/seed/`
  - Backend service modifications
  - Frontend settings page modifications

**Reference Documents**:
- Master Strategy: `docs/AI_DEVELOPMENT_STRATEGY.md`
- Workflow B Specification: `docs/workflows/WORKFLOW_B_FAST_TRACK.md`
- Agent Prompts: `docs/prompts/agents/`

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

Episode generation in PodForger can take 30-60 minutes. Users need to be notified when their episodes are ready to listen. This feature implements:

1. **In-App Notifications** (All Users): When an episode completes, create a `user_notification` record visible in the notification bell dropdown.

2. **Email Notifications** (Paid Subscribers Only): If the user has an active paid subscription (pro, creator, etc.) AND has enabled `email_on_episode_complete` preference, send an email via Brevo.

3. **Rate Limiting**: Limit email notifications to a configurable maximum per day per user (default: 5) to prevent abuse and control Brevo costs.

4. **Frontend Restriction**: Grey out the email notification toggle for free users with a message indicating it's a Pro feature.

### Feature ID
- **ID**: F097
- **Phase**: Phase 5 (Polish)
- **Priority**: MEDIUM
- **Effort Estimate**: Small (1-2 days)

### Dependencies
- **Depends On**:
  - F060: User Notifications (provides `user_notifications` table and service) - COMPLETE
  - F047: Subscription/Billing System (provides tier checking) - COMPLETE
  - Existing Brevo email service integration - COMPLETE
- **Blocks**: None

### Affected Modules
Check all that apply:
- [x] Backend (Python/FastAPI)
- [x] Frontend (Next.js/React)
- [ ] Database (PostgreSQL) - No schema changes
- [ ] TTS Service
- [x] Task Queue / Worker (audio_tasks.py)
- [ ] Documentation Only

### Related Documents
- **User Notifications**: Model at `backend/app/models/user_notification.py`
- **User Preferences**: Model at `backend/app/models/user_preference.py` (field `email_on_episode_complete` exists)
- **Brevo Email Service**: `backend/app/services/brevo_email_service.py`
- **Episode State Machine**: `backend/app/services/episode_state_machine.py`
- **Audio Tasks**: `backend/app/tasks/audio_tasks.py` (completion hook point)
- **Settings Page**: `frontend/app/(dashboard)/dashboard/settings/page.tsx`

---

## 2. Database Changes

### Schema Changes Required
- [x] **NO** - No database schema changes (skip to Section 3)

**Note**: All required infrastructure already exists:
- `user_notifications` table with `episode_completed` type
- `user_preferences.email_on_episode_complete` field (defaults to `true`)
- `subscriptions` table for tier checking

---

## 3. API Changes

### API Changes Required
- [x] **NO** - No API endpoint changes (skip to Section 4)

**Note**: Using existing APIs:
- `POST /api/v1/notifications` - Create notification (internal use)
- `GET /api/v1/notifications` - Fetch user notifications
- `GET /api/v1/user/preferences` - Get preferences including `email_on_episode_complete`
- `PATCH /api/v1/user/preferences` - Update preferences

---

## 4. Seed Data / Configuration

### Seed Data Required
- [x] **YES** - Configuration for email rate limiting needed

---

### 4.1 Seed SQL File

#### File Details
- **File Name**: `020_f097_episode_notification_config.sql`
- **Location**: `database/seed/`

#### Seed SQL Content
```sql
-- F097: Episode Completion Notifications Configuration
-- Description: Configuration values for episode completion notification rate limiting
-- Idempotent: Can be run multiple times safely

-- Rate limit for episode completion emails per user per day
INSERT INTO podforger_config (module, config_key, config_value, value_type, description, is_editable)
VALUES
  ('notifications', 'episode_complete_email_daily_limit', '5', 'integer',
   'Maximum number of episode completion emails a user can receive per day', true)
ON CONFLICT (module, config_key) DO UPDATE
  SET config_value = EXCLUDED.config_value,
      value_type = EXCLUDED.value_type,
      description = EXCLUDED.description,
      is_editable = EXCLUDED.is_editable;
```

#### Seed Data Testing
- [x] Seed file is idempotent (uses ON CONFLICT)
- [ ] Seed file tested manually: `psql < database/seed/020_f097_episode_notification_config.sql`
- [ ] Seed file can be run multiple times without errors
- [ ] Seed data appears correctly in database

#### Rollback Seed Data (if needed)
```sql
-- Rollback seed data if deployment fails
DELETE FROM podforger_config
WHERE module = 'notifications'
  AND config_key = 'episode_complete_email_daily_limit';
```

---

### 4.2 Environment Variables

**No new environment variables required** - Brevo API key already configured.

---

## 5. Test Requirements

### Test Coverage Target
- **Minimum Coverage**: 85%
- **Target Coverage**: 90%+

---

### 5.1 Unit Tests

**Backend Test Files**:
- `backend/tests/unit/services/test_episode_notification_service.py` (NEW)
- `backend/tests/unit/services/test_brevo_email_service.py` (MODIFY - add episode complete tests)

**Test Cases Required**:

#### Test Case 1: In-App Notification Creation
```python
@pytest.mark.asyncio
async def test_create_episode_completed_notification():
    """Test that in-app notification is created when episode completes"""
    # Arrange
    user_id = 1
    podcast_title = "Test Podcast"
    episode_id = 100
    episode_title = "Episode 1"

    # Act
    notification = await notification_service.create_episode_completed_notification(
        user_id=user_id,
        podcast_id=1,
        podcast_title=podcast_title,
        episode_id=episode_id,
        episode_title=episode_title
    )

    # Assert
    assert notification["notification_type"] == "episode_completed"
    assert notification["user_id"] == user_id
    assert podcast_title in notification["title"]
    assert episode_title in notification["message"]
```

#### Test Case 2: Email Sent for Paid User with Preference Enabled
```python
@pytest.mark.asyncio
async def test_send_episode_complete_email_paid_user_enabled():
    """Test that email is sent for paid user with email preference enabled"""
    # Arrange - paid user with email_on_episode_complete=True

    # Act
    result = await brevo_service.send_episode_completed_email(...)

    # Assert
    assert result is True
```

#### Test Case 3: Email NOT Sent for Free User
```python
@pytest.mark.asyncio
async def test_no_email_for_free_user():
    """Test that email is NOT sent for free tier user"""
    # Arrange - free user

    # Act
    result = await episode_notification_service.notify_episode_completed(...)

    # Assert - email should not be sent
    mock_brevo.send_episode_completed_email.assert_not_called()
```

#### Test Case 4: Email NOT Sent When Preference Disabled
```python
@pytest.mark.asyncio
async def test_no_email_when_preference_disabled():
    """Test that email is NOT sent when user has email_on_episode_complete=False"""
    # Arrange - paid user with preference disabled

    # Act
    result = await episode_notification_service.notify_episode_completed(...)

    # Assert
    mock_brevo.send_episode_completed_email.assert_not_called()
```

#### Test Case 5: Rate Limiting - Under Limit
```python
@pytest.mark.asyncio
async def test_email_sent_under_rate_limit():
    """Test that email is sent when under daily rate limit"""
    # Arrange - user has sent 3 emails today, limit is 5

    # Act
    result = await episode_notification_service.notify_episode_completed(...)

    # Assert
    assert result.email_sent is True
```

#### Test Case 6: Rate Limiting - At Limit
```python
@pytest.mark.asyncio
async def test_email_blocked_at_rate_limit():
    """Test that email is blocked when at daily rate limit"""
    # Arrange - user has sent 5 emails today, limit is 5

    # Act
    result = await episode_notification_service.notify_episode_completed(...)

    # Assert
    assert result.email_sent is False
    assert result.rate_limited is True
```

#### Test Case 7: Config Value Retrieval
```python
@pytest.mark.asyncio
async def test_get_email_daily_limit_from_config():
    """Test retrieval of email daily limit from podforger_config"""
    # Act
    limit = await config_service.get_typed_config(
        module="notifications",
        key="episode_complete_email_daily_limit"
    )

    # Assert
    assert isinstance(limit, int)
    assert limit == 5  # Default value
```

**Additional Test Cases**:
- [ ] Test with valid input (happy path)
- [ ] Test with invalid input (validation errors)
- [ ] Test with edge cases (boundary values)
- [ ] Test error handling (Brevo API failure)
- [ ] Test database interactions (notification creation)
- [ ] Test rate limit counter increment

---

### 5.2 Integration Tests

**Test File**: `backend/tests/integration/services/test_episode_notification_integration.py` (NEW)

**Test Cases Required**:
- [ ] Test full notification flow (episode completes -> notification created -> email sent)
- [ ] Test database persistence of notification
- [ ] Test rate limit tracking with real database
- [ ] Test tier service integration for paid user check
- [ ] Test preference retrieval integration

---

### 5.3 Frontend Tests

**Test File**: `frontend/tests/unit/components/settings/NotificationRow.test.tsx` (MODIFY)

**Test Cases Required**:
- [ ] Email toggle renders enabled for pro users
- [ ] Email toggle renders disabled (greyed out) for free users
- [ ] "Pro feature" message appears for free users
- [ ] Toggle change calls API correctly for pro users
- [ ] Toggle is non-interactive for free users

**Test File**: `frontend/tests/e2e/specs/episode-notifications.spec.ts` (NEW)

**E2E Test Cases**:
- [ ] Free user sees greyed out email toggle with Pro badge
- [ ] Pro user sees enabled email toggle
- [ ] Pro user can toggle email notification setting

---

## 6. Security Considerations

### Security Requirements
- [x] **Authentication Required**: Yes (notifications are user-specific)
- [x] **Authorization Required**: Tier check for email notifications (paid subscribers only)
- [x] **Input Validation**: Episode ID and user ID validation
- [x] **Output Sanitization**: Email content sanitized (podcast/episode titles)

---

### 6.1 Input Validation

**Fields to Validate**:
| Field | Validation Rules |
|-------|------------------|
| episode_id | Must be valid integer, must belong to user's podcast |
| user_id | Must be authenticated user, must own the podcast |
| podcast_title | Sanitize for email HTML (prevent XSS) |
| episode_title | Sanitize for email HTML (prevent XSS) |

---

### 6.2 Security Checklist

- [x] **SQL Injection Prevention**: Using SQLAlchemy ORM with parameterized queries
- [x] **XSS Prevention**: Email templates use sanitized content
- [x] **Authentication**: User ID from authenticated session
- [x] **Authorization**: Tier check ensures only paid users get emails
- [x] **Rate Limiting**: Daily email limit prevents abuse
- [x] **Secrets Management**: Brevo API key from environment variables

---

## 7. Performance Requirements

### Performance Targets

| Metric | Target | Measurement Method |
|--------|--------|-------------------|
| Notification Creation | < 50ms | Application logs |
| Email Sending | < 2s (async) | Brevo webhook |
| Rate Limit Check | < 10ms | Query time |

---

### 7.1 Database Performance

**Rate Limit Query Optimization**:
```sql
-- Efficient query to count today's emails for a user
SELECT COUNT(*)
FROM email_verification_events
WHERE user_id = :user_id
  AND event_type = 'episode_completed_email_sent'
  AND created_date >= CURRENT_DATE;
```

**Index Considerations**:
- `email_verification_events` table already has index on `(user_id, event_type, created_date)`

---

## 8. Implementation Details

### 8.1 Backend Implementation

**Files to Create**:
- `backend/app/services/episode_notification_service.py` - Orchestrates notifications

**Files to Modify**:
- `backend/app/services/brevo_email_service.py` - Add `send_episode_completed_email()` method
- `backend/app/tasks/audio_tasks.py` - Hook into episode completion (after line ~267)

---

#### 8.1.1 EpisodeNotificationService (NEW)

**Location**: `backend/app/services/episode_notification_service.py`

```python
"""
Episode Notification Service

Handles notification logic when episodes complete generation.
- Creates in-app notifications for all users
- Sends email notifications for paid subscribers (with preference enabled)
- Enforces rate limiting on email notifications
"""

from datetime import datetime, UTC
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.models.user import User
from app.models.user_preference import UserPreference
from app.models.email_verification_event import EmailVerificationEvent
from app.models.podforger_config import PodforgerConfig
from app.services.user_notification_service import UserNotificationService
from app.services.brevo_email_service import BrevoEmailService
from app.services.tier_service import TierService


class EpisodeNotificationService:
    """Service for handling episode completion notifications"""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.notification_service = UserNotificationService(db)
        self.brevo_service = BrevoEmailService()
        self.tier_service = TierService(db)

    async def notify_episode_completed(
        self,
        user_id: int,
        podcast_id: int,
        podcast_title: str,
        episode_id: int,
        episode_title: str,
    ) -> dict:
        """
        Notify user that their episode has completed generation.

        1. Always creates in-app notification
        2. Sends email if:
           - User has paid subscription (pro, creator)
           - User preference email_on_episode_complete is True
           - User is under daily email rate limit

        Args:
            user_id: Owner of the podcast
            podcast_id: ID of the podcast
            podcast_title: Title of the podcast (for notification text)
            episode_id: ID of the completed episode
            episode_title: Title of the episode (for notification text)

        Returns:
            dict with keys:
                - notification_created: bool
                - email_sent: bool
                - email_skipped_reason: str | None (if email not sent)
        """
        result = {
            "notification_created": False,
            "email_sent": False,
            "email_skipped_reason": None,
        }

        # 1. Always create in-app notification
        await self.notification_service.create_episode_completed_notification(
            user_id=user_id,
            podcast_id=podcast_id,
            podcast_title=podcast_title,
            episode_id=episode_id,
            episode_title=episode_title,
        )
        result["notification_created"] = True

        # 2. Check if user qualifies for email notification

        # 2a. Check if user has paid subscription
        tier = await self.tier_service.get_user_tier(user_id)
        if tier == "free":
            result["email_skipped_reason"] = "free_tier"
            return result

        # 2b. Check user preference
        user = await self._get_user_with_preferences(user_id)
        if not user or not user.preferences:
            result["email_skipped_reason"] = "no_preferences"
            return result

        if not user.preferences.email_on_episode_complete:
            result["email_skipped_reason"] = "preference_disabled"
            return result

        # 2c. Check rate limit
        daily_limit = await self._get_email_daily_limit()
        emails_sent_today = await self._count_emails_sent_today(user_id)

        if emails_sent_today >= daily_limit:
            result["email_skipped_reason"] = "rate_limited"
            return result

        # 3. Send email
        email_sent = await self.brevo_service.send_episode_completed_email(
            user_id=user_id,
            to_email=user.email,
            first_name=user.first_name or "Podcaster",
            podcast_title=podcast_title,
            episode_title=episode_title,
            episode_id=episode_id,
            db=self.db,
        )

        result["email_sent"] = email_sent
        return result

    async def _get_user_with_preferences(self, user_id: int) -> User | None:
        """Get user with preferences eagerly loaded"""
        from sqlalchemy.orm import selectinload

        stmt = (
            select(User)
            .options(selectinload(User.preferences))
            .where(User.user_id == user_id)
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def _get_email_daily_limit(self) -> int:
        """Get daily email limit from config, default to 5"""
        stmt = select(PodforgerConfig).where(
            PodforgerConfig.module == "notifications",
            PodforgerConfig.config_key == "episode_complete_email_daily_limit",
        )
        result = await self.db.execute(stmt)
        config = result.scalar_one_or_none()

        if config:
            return config.typed_value
        return 5  # Default fallback

    async def _count_emails_sent_today(self, user_id: int) -> int:
        """Count episode completion emails sent to user today"""
        today_start = datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0)

        stmt = select(func.count()).where(
            EmailVerificationEvent.user_id == user_id,
            EmailVerificationEvent.event_type == "episode_completed_email_sent",
            EmailVerificationEvent.created_date >= today_start,
        )
        result = await self.db.execute(stmt)
        return result.scalar() or 0
```

---

#### 8.1.2 BrevoEmailService Modification

**Location**: `backend/app/services/brevo_email_service.py`

**Add new method**:

```python
async def send_episode_completed_email(
    self,
    user_id: int,
    to_email: str,
    first_name: str,
    podcast_title: str,
    episode_title: str,
    episode_id: int,
    db: AsyncSession,
) -> bool:
    """
    Send email notification when episode generation completes.

    Args:
        user_id: User ID for tracking
        to_email: Recipient email address
        first_name: User's first name for personalization
        podcast_title: Name of the podcast
        episode_title: Title of the completed episode
        episode_id: ID for generating episode URL
        db: Database session for event tracking

    Returns:
        True if email sent successfully, False otherwise
    """
    subject = f"Your episode is ready: {episode_title}"
    html_content = self._get_episode_completed_template(
        first_name=first_name,
        podcast_title=podcast_title,
        episode_title=episode_title,
        episode_id=episode_id,
    )

    return await self._send_email(
        user_id=user_id,
        to_email=to_email,
        subject=subject,
        html_content=html_content,
        event_type="episode_completed_email_sent",
        db=db,
    )

def _get_episode_completed_template(
    self,
    first_name: str,
    podcast_title: str,
    episode_title: str,
    episode_id: int,
) -> str:
    """Generate HTML email template for episode completion"""
    # Sanitize inputs for HTML
    from html import escape
    first_name = escape(first_name)
    podcast_title = escape(podcast_title)
    episode_title = escape(episode_title)

    episode_url = f"{self.frontend_url}/episodes/{episode_id}"

    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
    </head>
    <body style="margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background-color: #0a0a0a;">
        <table width="100%" cellpadding="0" cellspacing="0" style="max-width: 600px; margin: 0 auto; padding: 20px;">
            <tr>
                <td style="background: linear-gradient(135deg, #667eea 0%, #1DB954 100%); padding: 30px; border-radius: 12px 12px 0 0;">
                    <h1 style="color: white; margin: 0; font-size: 24px;">Episode Ready!</h1>
                </td>
            </tr>
            <tr>
                <td style="background-color: #1a1a1a; padding: 30px; border-radius: 0 0 12px 12px;">
                    <p style="color: #e0e0e0; font-size: 16px; line-height: 1.6; margin: 0 0 20px 0;">
                        Hi {first_name},
                    </p>
                    <p style="color: #e0e0e0; font-size: 16px; line-height: 1.6; margin: 0 0 20px 0;">
                        Great news! Your episode <strong style="color: #1DB954;">"{episode_title}"</strong>
                        for <strong>{podcast_title}</strong> has finished generating and is ready to listen.
                    </p>
                    <table width="100%" cellpadding="0" cellspacing="0">
                        <tr>
                            <td align="center" style="padding: 20px 0;">
                                <a href="{episode_url}"
                                   style="background-color: #1DB954; color: white; padding: 14px 32px;
                                          text-decoration: none; border-radius: 25px; font-weight: 600;
                                          display: inline-block;">
                                    Listen Now
                                </a>
                            </td>
                        </tr>
                    </table>
                    <p style="color: #888; font-size: 14px; margin: 20px 0 0 0; text-align: center;">
                        You can manage your email notifications in your
                        <a href="{self.frontend_url}/dashboard/settings" style="color: #1DB954;">account settings</a>.
                    </p>
                </td>
            </tr>
            <tr>
                <td style="padding: 20px; text-align: center;">
                    <p style="color: #666; font-size: 12px; margin: 0;">
                        PodForger - AI-Powered Podcast Generation
                    </p>
                </td>
            </tr>
        </table>
    </body>
    </html>
    """
```

---

#### 8.1.3 Audio Tasks Hook

**Location**: `backend/app/tasks/audio_tasks.py`

**Modify** the `execute_full_audio_pipeline()` function, adding after the state transition to COMPLETED (around line 267-310):

```python
# After: await episode_service.transition_state(episode_id, EpisodeStatus.COMPLETED.value)

# F097: Send notifications on episode completion
try:
    from app.services.episode_notification_service import EpisodeNotificationService

    # Get episode with podcast relationship for notification
    episode = await session.get(Episode, episode_id)
    if episode and episode.podcast:
        notification_service = EpisodeNotificationService(session)
        notification_result = await notification_service.notify_episode_completed(
            user_id=episode.podcast.user_id,
            podcast_id=episode.podcast_id,
            podcast_title=episode.podcast.title,
            episode_id=episode_id,
            episode_title=episode.title,
        )
        logger.info(
            "Episode completion notification sent",
            episode_id=episode_id,
            notification_created=notification_result["notification_created"],
            email_sent=notification_result["email_sent"],
            email_skipped_reason=notification_result.get("email_skipped_reason"),
        )
except Exception as e:
    # Don't fail the task if notification fails
    logger.error(
        "Failed to send episode completion notification",
        episode_id=episode_id,
        error=str(e),
    )
```

---

### 8.2 Frontend Implementation

**Files to Modify**:
- `frontend/app/(dashboard)/dashboard/settings/page.tsx` - Add tier check for email toggle

---

#### 8.2.1 Settings Page Modification

**Location**: `frontend/app/(dashboard)/dashboard/settings/page.tsx`

**Changes**:

1. Import `useUserTier` hook:
```typescript
import { useUserTier } from '@/lib/hooks/useUserTier';
```

2. Add hook call in component:
```typescript
const { isFree, isLoading: tierLoading } = useUserTier();
```

3. Modify the `NotificationRow` for email notifications to check tier:

```typescript
{/* Email Notification Toggles - Pro Feature Gate */}
<NotificationRow
  id="emailOnEpisodeComplete"
  label="Episode Complete"
  description={
    isFree
      ? "Upgrade to Pro to receive email notifications"
      : "When an episode finishes generating"
  }
  checked={!isFree && (preferences?.emailOnEpisodeComplete ?? true)}
  onCheckedChange={(checked) => handleNotificationToggle('emailOnEpisodeComplete', checked)}
  disabled={updatePreferences.isPending || isFree}
  testId="notification-episode-complete"
  proFeature={isFree}
/>
```

4. Update the `NotificationRow` component to show Pro badge:

```typescript
function NotificationRow({
  id,
  label,
  description,
  checked,
  onCheckedChange,
  disabled,
  testId,
  proFeature,  // NEW PROP
}: {
  id: string;
  label: string;
  description: string;
  checked: boolean;
  onCheckedChange: (checked: boolean) => void;
  disabled?: boolean;
  testId?: string;
  proFeature?: boolean;  // NEW PROP
}) {
  return (
    <div
      className={cn(
        "flex items-center justify-between py-3 border-b border-white/[0.04] last:border-0",
        proFeature && "opacity-60"
      )}
      data-testid={testId}
    >
      <div className="space-y-0.5 pr-4">
        <div className="flex items-center gap-2">
          <Label htmlFor={id} className={cn(
            "text-sm font-medium",
            proFeature ? "cursor-not-allowed" : "cursor-pointer"
          )}>
            {label}
          </Label>
          {proFeature && (
            <span className="px-1.5 py-0.5 text-[10px] font-medium rounded bg-primary/20 text-primary">
              PRO
            </span>
          )}
        </div>
        <p className="text-xs text-muted-foreground">{description}</p>
      </div>
      <Switch
        id={id}
        checked={checked}
        onCheckedChange={onCheckedChange}
        disabled={disabled}
        className={cn(
          "data-[state=checked]:bg-primary data-[state=unchecked]:bg-white/[0.1]",
          "data-[state=unchecked]:border data-[state=unchecked]:border-primary/30",
          proFeature && "cursor-not-allowed"
        )}
        data-testid={testId ? `${testId}-switch` : undefined}
      />
    </div>
  );
}
```

5. Apply same pattern to other email notification toggles (episode error, podcast invite, weekly digest):

```typescript
<NotificationRow
  id="emailOnEpisodeError"
  label="Episode Error"
  description={
    isFree
      ? "Upgrade to Pro to receive email notifications"
      : "When an episode generation fails"
  }
  checked={!isFree && (preferences?.emailOnEpisodeError ?? true)}
  onCheckedChange={(checked) => handleNotificationToggle('emailOnEpisodeError', checked)}
  disabled={updatePreferences.isPending || isFree}
  testId="notification-episode-error"
  proFeature={isFree}
/>
```

---

## 9. Rollback Plan

### Rollback Triggers
Rollback should be initiated if:
- [ ] Email notifications cause excessive Brevo costs
- [ ] Notification service causes audio task failures
- [ ] Rate limiting doesn't work correctly

---

### 9.1 Rollback Steps

**Step 1: Disable Email Notifications (Quick Fix)**
```sql
-- Set daily limit to 0 to effectively disable emails
UPDATE podforger_config
SET config_value = '0'
WHERE module = 'notifications'
  AND config_key = 'episode_complete_email_daily_limit';
```

**Step 2: Revert Code (Full Rollback)**
```bash
git revert <commit-sha>
git push origin main
```

**Step 3: Remove Seed Data**
```sql
DELETE FROM podforger_config
WHERE module = 'notifications'
  AND config_key = 'episode_complete_email_daily_limit';
```

---

## 10. Acceptance Criteria

### Functional Criteria
- [x] All users receive in-app notifications when their episodes complete
- [x] Paid subscribers (pro, creator) receive email notifications (if preference enabled)
- [x] Free users do NOT receive email notifications
- [x] Free users see greyed-out email toggle with "PRO" badge
- [x] Rate limiting prevents more than 5 emails/day per user (default)
- [x] Rate limit is configurable via `podforger_config`

### Technical Criteria
- [x] Notification created in `user_notifications` table
- [x] Email tracked in `email_verification_events` table
- [x] Notification visible in NotificationBell dropdown
- [x] No console errors in frontend
- [x] Audio task doesn't fail if notification fails (graceful error handling)

### Testing Criteria
- [ ] All unit tests pass
- [ ] All integration tests pass
- [ ] Test coverage >= 85%
- [ ] Manual testing completed

---

## 11. Definition of Done

### Code Quality
- [ ] TDD followed (tests written before implementation)
- [ ] All tests pass (100% pass rate)
- [ ] Test coverage >= 85%
- [ ] No linting errors (`ruff check` passes)
- [ ] No type errors (`mypy` passes)

### Documentation
- [x] This design document complete
- [ ] Code comments added for complex logic
- [ ] Docstrings added for all public functions

### Database
- [ ] Seed data created and tested
- [ ] Seed data committed to repo

### Code Review
- [ ] Implementation report generated
- [ ] Code review report generated
- [ ] Code review PASSED (zero CRITICAL, zero HIGH issues)

### Deployment Ready
- [ ] Feature works locally
- [ ] Rollback procedure documented and tested

---

## Cross-References

### Related Documents
- **Implementation Prompt (Backend)**: `docs/prompts/F097-backend-implementation-prompt.md`
- **Implementation Prompt (Frontend)**: `docs/prompts/F097-frontend-implementation-prompt.md`
- **Review Prompt**: `docs/prompts/F097-review-prompt.md`
- **Agent Launch**: `docs/prompts/F097-agent-launch.md`

### Related Features
- **Depends On**: F060 (Notifications), F047 (Subscriptions)
- **Related**: F080 (Feedback System - similar rate limiting pattern)

---

**Document End**
