# Design Document: F043-Part3 - User Preferences UI & Unsubscribe Flow

**Feature ID**: F043-Part3
**Feature Name**: User Preferences UI & Unsubscribe Flow
**Parent Feature**: F043 - Email Newsletter System
**Priority**: HIGH
**Effort Estimate**: Medium (2 days)
**Dependencies**: F043-Part1, F043-Part2 (Email infrastructure and newsletter system must be complete)
**Phase**: Phase 2 Completion
**Created**: 2025-11-09
**Status**: Planning

---

## 1. Overview

### 1.1 Purpose

Provide users with UI controls to manage email notification preferences and implement CAN-SPAM compliant one-click unsubscribe functionality for all email types.

### 1.2 Problem Statement

**Current State** (After Parts 1 & 2):
- Email infrastructure exists (SMTP, templates, email_logs)
- Weekly newsletter being sent automatically
- User preferences stored in database (`user_preferences` table)
- NO UI for users to manage email preferences
- NO unsubscribe flow (CAN-SPAM violation)
- Unsubscribe links in emails point nowhere

**Consequences Without Preference UI**:
1. **CAN-SPAM Violation**: No working unsubscribe link (legal risk)
2. **User Frustration**: Can't disable unwanted emails
3. **Spam Complaints**: Users mark emails as spam (damages sender reputation)
4. **Support Burden**: Manual unsubscribe requests to support team
5. **Poor UX**: No transparency into email settings

### 1.3 Goals

**Primary Goals**:
- User settings page for email preferences (Settings → Notifications)
- Toggle controls for each email type:
  - Episode complete notifications
  - Episode error notifications
  - Weekly digest
  - Marketing emails
- One-click unsubscribe from email links (CAN-SPAM compliant)
- Unsubscribe confirmation page
- Re-subscribe capability (if user changes mind)
- Update user preferences via API

**Secondary Goals**:
- Email preference preview (show sample email)
- Unsubscribe analytics (track opt-out rates)
- Preference change confirmation email
- Bulk unsubscribe (unsubscribe from all email types)

### 1.4 Non-Goals

- **Email frequency control** (e.g., daily vs. weekly) - only on/off for MVP
- **Email time preference** (send at specific time) - future feature
- **Email digest customization** (choose which podcasts) - future feature
- **Email format preference** (HTML vs. plaintext) - always send both
- **Advanced segmentation** (per-podcast preferences) - future feature

### 1.5 Success Criteria

✅ Settings page with email preference toggles
✅ Preferences saved to `user_preferences` table
✅ One-click unsubscribe link works from emails
✅ Unsubscribe confirmation page displayed
✅ Unsubscribed users don't receive emails
✅ User can re-subscribe from settings page
✅ Preference changes reflected immediately
✅ CAN-SPAM compliant (unsubscribe within 10 days)
✅ Unsubscribe link includes secure token (no authentication required)
✅ Accessibility compliant (keyboard navigation, screen reader)
✅ Mobile-responsive (works on phones)
✅ Test coverage ≥ 85%

---

## 2. Database Changes

### 2.1 New Tables

#### Table: `unsubscribe_tokens`

**Purpose**: Store secure tokens for one-click unsubscribe links.

**Fields**:
| Field | Type | Nullable | Default | Description |
|-------|------|----------|---------|-------------|
| token_id | INTEGER (PK) | NO | auto | Primary key |
| user_id | INTEGER (FK) | NO | - | User who owns token |
| token | VARCHAR(64) | NO | - | Secure random token |
| email_type | VARCHAR(50) | YES | NULL | Specific email type (NULL = all) |
| created_at | TIMESTAMP WITH TIME ZONE | NO | now() | Token creation timestamp |
| expires_at | TIMESTAMP WITH TIME ZONE | NO | now() + 90 days | Token expiration |
| used_at | TIMESTAMP WITH TIME ZONE | YES | NULL | When token was used |
| is_active | BOOLEAN | NO | TRUE | Whether token is active |

**Indexes**:
- PRIMARY KEY on (token_id)
- UNIQUE INDEX: `idx_unsubscribe_tokens_token` on (token) (for quick lookup)
- INDEX: `idx_unsubscribe_tokens_user_id` on (user_id)
- INDEX: `idx_unsubscribe_tokens_active` on (is_active, expires_at) WHERE is_active=TRUE

**Constraints**:
- CHECK: `ck_unsubscribe_tokens_email_type` - email_type IN ('episode_complete', 'episode_failed', 'weekly_digest', 'marketing', NULL)
- FOREIGN KEY: user_id → users(user_id) ON DELETE CASCADE

**Triggers**:
- No triggers needed

**Why this table?**
- Unsubscribe links must work WITHOUT authentication (CAN-SPAM requirement)
- Tokens provide secure, one-time-use authentication
- Tokens expire after 90 days (GDPR data minimization)
- Can unsubscribe from specific email type or all emails

---

### 2.2 Modified Tables

**No table modifications required.**

The existing `user_preferences` table already has email toggle columns:
- `email_on_episode_complete` (BOOLEAN, default: true)
- `email_on_episode_error` (BOOLEAN, default: true)
- `email_on_podcast_invite` (BOOLEAN, default: true)
- `email_weekly_digest` (BOOLEAN, default: false)
- `email_marketing` (BOOLEAN, default: false)

These will be updated by the preference UI.

---

### 2.3 Seed Data

**No seed data required.**

---

### 2.4 Migration Required

**Yes - Alembic migration required.**

**Migration File**: `backend/alembic/versions/YYYY_MM_DD_HHMM_f043_part3_unsubscribe_tokens.py`

**Migration Tasks**:
1. Create `unsubscribe_tokens` table
2. Add indexes
3. Add CHECK constraint for email_type
4. Add foreign key to users table

**Downgrade**:
- Drop `unsubscribe_tokens` table

---

## 3. API Changes

### 3.1 New Endpoints

#### GET /api/v1/users/me/preferences

**Purpose**: Get current user's email preferences (authenticated).

**Authentication**: Required (JWT)

**Response** (200):
```json
{
  "user_id": 123,
  "email_on_episode_complete": true,
  "email_on_episode_error": true,
  "email_on_podcast_invite": true,
  "email_weekly_digest": false,
  "email_marketing": false,
  "theme": "light"
}
```

---

#### PATCH /api/v1/users/me/preferences

**Purpose**: Update user's email preferences (authenticated).

**Authentication**: Required (JWT)

**Request**:
```json
{
  "email_on_episode_complete": false,
  "email_weekly_digest": true
}
```

**Response** (200):
```json
{
  "user_id": 123,
  "email_on_episode_complete": false,
  "email_on_episode_error": true,
  "email_on_podcast_invite": true,
  "email_weekly_digest": true,
  "email_marketing": false,
  "updated_at": "2025-11-09T10:30:00Z"
}
```

**Validation**:
- At least one field must be provided
- Only email preference fields can be updated via this endpoint
- Boolean values only

---

#### POST /api/v1/unsubscribe/generate-token

**Purpose**: Generate unsubscribe token for user (internal use only, not exposed to public).

**Authentication**: Internal service-to-service

**Request**:
```json
{
  "user_id": 123,
  "email_type": "weekly_digest"
}
```

**Response** (201):
```json
{
  "token": "a1b2c3d4e5f6...",
  "unsubscribe_url": "https://podforger.com/unsubscribe?token=a1b2c3d4e5f6...",
  "expires_at": "2025-02-09T10:30:00Z"
}
```

---

#### GET /api/v1/unsubscribe

**Purpose**: One-click unsubscribe (CAN-SPAM compliant).

**Authentication**: None (uses token)

**Query Parameters**:
- `token` (required): Unsubscribe token from email link

**Response** (200 - HTML page):
```html
<!DOCTYPE html>
<html>
<head><title>Unsubscribed</title></head>
<body>
  <h1>You've been unsubscribed</h1>
  <p>You will no longer receive [email type] emails.</p>
  <p>Changed your mind? <a href="/settings">Update your preferences</a></p>
</body>
</html>
```

**Error Responses**:
- 400: Invalid or expired token
- 404: Token not found

**Side Effects**:
- Updates `user_preferences` table (sets email type to FALSE)
- Marks token as used (`used_at` timestamp)
- Creates audit log (optional)

---

#### POST /api/v1/unsubscribe/confirm

**Purpose**: Confirm unsubscribe with POST (for email clients that pre-fetch links).

**Authentication**: None (uses token)

**Request**:
```json
{
  "token": "a1b2c3d4e5f6..."
}
```

**Response** (200):
```json
{
  "message": "Unsubscribed successfully",
  "email_type": "weekly_digest"
}
```

---

### 3.2 Modified Endpoints

**No existing endpoints modified.**

---

## 4. Frontend Changes

### 4.1 New Pages

#### Settings → Notifications Page

**Route**: `/settings/notifications`

**Components**:
- Email preference toggles (5 toggle switches)
- Save button
- Success/error toast notifications
- Loading states

**UI Layout**:
```
+---------------------------------------+
| Settings                              |
| > Notifications                       |
+---------------------------------------+
| Email Notifications                   |
|                                       |
| Episode Complete        [Toggle: ON]  |
| Get notified when episode is ready    |
|                                       |
| Episode Failed          [Toggle: ON]  |
| Get notified if episode fails         |
|                                       |
| Weekly Digest          [Toggle: OFF]  |
| Receive weekly summary of new episodes|
|                                       |
| Marketing Emails       [Toggle: OFF]  |
| Product updates and special offers    |
|                                       |
| [Save Preferences]                    |
+---------------------------------------+
```

---

#### Unsubscribe Confirmation Page

**Route**: `/unsubscribe`

**Query Parameters**: `?token=abc123`

**UI Layout**:
```
+---------------------------------------+
| Unsubscribed                          |
|                                       |
| You will no longer receive:           |
| • Weekly Digest emails                |
|                                       |
| Changed your mind?                    |
| [Update Preferences]                  |
|                                       |
| Or manage all notifications:          |
| [Go to Settings]                      |
+---------------------------------------+
```

**States**:
- Loading (verifying token)
- Success (unsubscribed)
- Error (invalid/expired token)

---

### 4.2 Modified Pages

**No existing pages modified.**

---

## 5. Test Requirements

### 5.1 Test Coverage Target

**Target**: 85%+ test coverage for preference service and unsubscribe logic.

---

### 5.2 Unit Tests

**File**: `backend/tests/unit/services/test_preference_service.py`

**Test Cases** (20+ tests):

1. **Preference Updates**:
   - `test_update_preference_saves_to_database`
   - `test_update_multiple_preferences_at_once`
   - `test_validates_boolean_values`
   - `test_rejects_invalid_preference_keys`

2. **Unsubscribe Token Generation**:
   - `test_generates_secure_random_token`
   - `test_token_is_unique`
   - `test_token_expires_in_90_days`
   - `test_token_links_to_user_id`
   - `test_token_can_specify_email_type`

3. **Unsubscribe Logic**:
   - `test_unsubscribe_with_valid_token`
   - `test_unsubscribe_updates_user_preferences`
   - `test_unsubscribe_marks_token_as_used`
   - `test_unsubscribe_with_expired_token_fails`
   - `test_unsubscribe_with_invalid_token_fails`
   - `test_unsubscribe_with_used_token_fails`
   - `test_unsubscribe_from_all_emails`

4. **Edge Cases**:
   - `test_token_cannot_be_reused`
   - `test_expired_tokens_cannot_be_used`
   - `test_user_can_resubscribe_via_settings`

---

### 5.3 Integration Tests

**File**: `backend/tests/integration/test_preference_workflow.py`

**Test Cases** (10+ tests):

1. `test_user_updates_preferences_via_api`
2. `test_preference_changes_reflected_in_database`
3. `test_unsubscribe_link_in_email_works`
4. `test_unsubscribed_user_doesnt_receive_emails`
5. `test_user_can_resubscribe_from_settings`
6. `test_unsubscribe_token_expires_after_90_days`
7. `test_multiple_unsubscribe_tokens_for_different_email_types`
8. `test_unsubscribe_from_all_sets_all_preferences_false`
9. `test_preference_update_requires_authentication`
10. `test_unsubscribe_requires_valid_token`

---

### 5.4 Frontend Tests

**File**: `frontend/tests/e2e/preferences.spec.ts`

**Test Cases** (10+ tests):

1. `test_preferences_page_loads`
2. `test_toggle_switches_work`
3. `test_save_button_saves_preferences`
4. `test_success_toast_shown_after_save`
5. `test_preferences_persisted_after_refresh`
6. `test_unsubscribe_page_loads_with_token`
7. `test_unsubscribe_updates_preferences`
8. `test_invalid_token_shows_error`
9. `test_keyboard_navigation_works`
10. `test_mobile_responsive`

---

## 6. Security Considerations

### 6.1 Unsubscribe Token Security

✅ **Cryptographically Secure**: Use `secrets.token_urlsafe(32)` (256 bits)
✅ **One-Time Use**: Mark token as used after unsubscribe
✅ **Time-Limited**: Tokens expire after 90 days
✅ **No User ID in URL**: Token is opaque (doesn't reveal user_id)
✅ **Rate Limiting**: Limit unsubscribe requests per IP (prevent abuse)

### 6.2 CAN-SPAM Compliance

**Requirements**:
- Unsubscribe link in every marketing email
- Unsubscribe processed within 10 business days
- One-click unsubscribe (no login required)
- Confirmation message displayed
- No re-subscription without explicit opt-in

### 6.3 Privacy Considerations

**GDPR Compliance**:
- User can see all email preferences (transparency)
- User can disable all emails (right to object)
- Unsubscribe tokens expire (data minimization)
- Preference changes logged (audit trail)

---

## 7. Performance Considerations

### 7.1 Performance Requirements

| Metric | Target | Measurement |
|--------|--------|-------------|
| **Preference update** | < 200ms | P95 |
| **Unsubscribe action** | < 300ms | P95 |
| **Token generation** | < 50ms | P95 |
| **Page load (preferences)** | < 1 second | P95 |

### 7.2 Optimization Strategies

**1. Database Indexing**:
- Unique index on `unsubscribe_tokens.token` for fast lookup
- Index on `is_active` + `expires_at` for cleanup queries

**2. Token Cleanup**:
```python
# Periodic cleanup of expired tokens (run daily)
async def cleanup_expired_tokens():
    await db.execute(
        delete(UnsubscribeToken).where(
            UnsubscribeToken.expires_at < datetime.utcnow()
        )
    )
```

---

## 8. Implementation Plan

### 8.1 Phase 1: Backend (Day 1, 6 hours)

**Tasks**:
1. Create Alembic migration for `unsubscribe_tokens` table
2. Create `UnsubscribeToken` model
3. Create `PreferenceService` with preference update logic
4. Create `UnsubscribeService` with token generation and unsubscribe logic
5. Implement API endpoints (preferences, unsubscribe)
6. Write unit tests (85%+ coverage)

**Deliverables**:
- Backend services implemented
- Unit tests passing

---

### 8.2 Phase 2: Frontend (Day 1-2, 8 hours)

**Tasks**:
1. Create Settings → Notifications page
2. Create preference toggle components
3. Integrate with API (GET/PATCH preferences)
4. Create unsubscribe confirmation page
5. Add loading states and error handling
6. Write E2E tests

**Deliverables**:
- Frontend pages implemented
- E2E tests passing

---

### 8.3 Phase 3: Integration & Testing (Day 2, 4 hours)

**Tasks**:
1. Integration testing (full workflow)
2. Test unsubscribe from actual emails
3. Test preference changes reflected in email sending
4. Accessibility testing (keyboard, screen reader)
5. Mobile testing
6. Update documentation

**Deliverables**:
- All tests passing
- Documentation complete
- Implementation report

---

## 9. Dependencies

### 9.1 Internal Dependencies

**Depends On (MUST BE COMPLETE FIRST)**:
- F043-Part1 (Email Infrastructure)
- F043-Part2 (Newsletter System)

---

### 9.2 External Dependencies

**No new external dependencies required.**

---

### 9.3 Configuration Requirements

**Environment Variables** (add to `.env`):
```bash
# Unsubscribe Token Configuration
UNSUBSCRIBE_TOKEN_EXPIRY_DAYS=90
UNSUBSCRIBE_BASE_URL=https://podforger.com
```

---

## 10. Rollback Plan

### 10.1 Rollback Triggers

- Unsubscribe flow broken (users can't unsubscribe)
- Preference updates not saving
- Frontend crashes on preferences page

### 10.2 Rollback Procedure

**Quick Rollback** (Frontend):
```bash
# Hide preferences page from navigation
FEATURE_FLAG_EMAIL_PREFERENCES=false
```

**Database Rollback**:
```bash
alembic downgrade -1  # Drop unsubscribe_tokens table
```

---

## 11. Acceptance Criteria

### 11.1 Functional Acceptance

- [ ] Settings → Notifications page displays all email preferences
- [ ] User can toggle each email preference on/off
- [ ] Preference changes saved to database
- [ ] Unsubscribe link in emails works
- [ ] Unsubscribe confirmation page displayed
- [ ] Unsubscribed users don't receive emails
- [ ] User can re-subscribe from settings page
- [ ] One-click unsubscribe (no login required)
- [ ] Unsubscribe token expires after 90 days
- [ ] Invalid tokens show error message

### 11.2 Technical Acceptance

- [ ] Test coverage ≥ 85%
- [ ] All tests passing
- [ ] No linting errors
- [ ] No type errors
- [ ] No security issues
- [ ] Migration successful
- [ ] Documentation updated

### 11.3 UX Acceptance

- [ ] Preferences page mobile-responsive
- [ ] Keyboard navigation works
- [ ] Screen reader accessible
- [ ] Loading states clear
- [ ] Error messages helpful
- [ ] Success feedback shown

---

## 12. Definition of Done

✅ **Implementation Complete**
✅ **Testing Complete**
✅ **Documentation Complete**
✅ **Quality Gates Passed**
✅ **Deployment Ready**

---

**Document End**
