# F092 - User Profile Deletion (Soft Delete)

**Feature ID**: F092
**Version**: 1.0
**Last Updated**: 2025-12-19
**Status**: Design
**Author**: AI Designer Agent
**Reviewer**: Sergio Gaspar
**Workflow**: Workflow A - Full Pipeline (database schema changes + multi-component)

---

## AI Development Strategy References

This document follows the **AI Development Strategy** (docs/AI_DEVELOPMENT_STRATEGY.md):
- **Workflow Type**: Workflow A - Full Pipeline (database schema changes required)
- **Agent Responsible**: Design Architect Agent (Phase 1)
- **Contract-First Development**: OpenAPI contracts defined in this document
- **Expected Outputs**:
  - This design document
  - Alembic migration for user status fields
  - OpenAPI contracts for new endpoint
  - Updated `docs/db_datamodel.md`
  - Updated `docs/api-design.md`

**Reference Documents**:
- Master Strategy: `docs/AI_DEVELOPMENT_STRATEGY.md`
- Workflow A Specification: `docs/workflows/WORKFLOW_A_FULL_PIPELINE.md`
- User Model: `backend/app/models/user.py`
- Settings Page: `frontend/app/(dashboard)/dashboard/settings/page.tsx`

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

F092 implements a **soft delete** mechanism for user profile deletion. Users can request to delete their account through the settings page, which will:

1. **Preserve user record** for legal data retention requirements (GDPR, billing records)
2. **Disable login** by clearing hashed password and setting `is_active = false`
3. **Make content inaccessible** by changing podcast/episode status to "deleted"
4. **Allow email reuse** by appending `_delYYMMDD` suffix to email
5. **Support admin recovery** through manual database restoration within retention period

This is NOT a hard delete - all data is retained but made inaccessible. Admins can still view deleted users for support and compliance purposes.

### Feature ID
- **ID**: F092
- **Phase**: Phase 5 (Polish)
- **Priority**: HIGH
- **Effort Estimate**: Medium (3-4 days)

### Dependencies
- **Depends On**:
  - F047: Stripe Integration - Must cancel Stripe subscription before deletion
  - F070: NextAuth.js - Session invalidation after deletion
  - F083: Public Library - Must handle subscriber cleanup
- **Blocks**: None

### Affected Modules
- [x] Backend (Python/FastAPI)
- [x] Frontend (Next.js/React)
- [x] Database (PostgreSQL)
- [ ] TTS Service
- [ ] Task Queue / Worker
- [ ] Documentation Only

### Related Documents
- **User Model**: `backend/app/models/user.py`
- **Settings Page**: `frontend/app/(dashboard)/dashboard/settings/page.tsx`
- **Database Schema**: `docs/db_datamodel.md` (users table)
- **API Design**: `docs/api-design.md`

---

## 2. Database Changes

### Schema Changes Required
- [x] **YES** - Database schema will be modified (complete sections below)
- [ ] **NO** - No database changes

---

### 2.1 Migration Details

#### Migration File
- **File Name**: `2025_12_19_1000_f092_user_profile_deletion.py`
- **Location**: `backend/alembic/versions/`

#### Migration Description
Adds soft delete fields to the `users` table:
1. `deleted_at` - Timestamp when user was deleted
2. `status` - Enum for user account status (active, deleted, suspended, under_review, reported)

#### Migration SQL (upgrade)
```sql
-- F092: Add user status enum type
CREATE TYPE user_status AS ENUM ('active', 'deleted', 'suspended', 'under_review', 'reported');

-- F092: Add deleted_at timestamp and status columns to users table
ALTER TABLE users
ADD COLUMN deleted_at TIMESTAMP WITH TIME ZONE NULL,
ADD COLUMN status user_status NOT NULL DEFAULT 'active';

-- F092: Create index for filtering active users
CREATE INDEX idx_users_status ON users(status) WHERE status = 'active';

-- F092: Create index for finding deleted users by deletion date
CREATE INDEX idx_users_deleted_at ON users(deleted_at) WHERE deleted_at IS NOT NULL;

-- F092: Update existing users to have 'active' status based on is_active
UPDATE users SET status = 'active' WHERE is_active = true;
UPDATE users SET status = 'suspended' WHERE is_active = false;
```

#### Migration SQL (downgrade)
```sql
-- F092: Remove indexes
DROP INDEX IF EXISTS idx_users_deleted_at;
DROP INDEX IF EXISTS idx_users_status;

-- F092: Remove columns
ALTER TABLE users DROP COLUMN IF EXISTS status;
ALTER TABLE users DROP COLUMN IF EXISTS deleted_at;

-- F092: Drop enum type
DROP TYPE IF EXISTS user_status;
```

#### Migration Testing Checklist
- [ ] Migration created in correct directory
- [ ] `upgrade()` function complete and tested
- [ ] `downgrade()` function complete and tested
- [ ] Migration tested: `alembic upgrade head` (no errors)
- [ ] Rollback tested: `alembic downgrade -1` (successful)
- [ ] Database state verified after migration
- [ ] Existing users have correct status based on is_active

---

### 2.2 Schema Documentation

#### Table Modified: `users`

**Action**: [x] Modified Existing

**New Fields**:
| Field Name | Type | Nullable | Default | Description |
|------------|------|----------|---------|-------------|
| deleted_at | TIMESTAMP WITH TIME ZONE | YES | NULL | Timestamp when user requested deletion |
| status | user_status (ENUM) | NO | 'active' | User account status: active, deleted, suspended, under_review, reported |

**Enum Definition - user_status**:
| Value | Description |
|-------|-------------|
| `active` | Normal active user account |
| `deleted` | User requested account deletion (soft delete) |
| `suspended` | Account suspended by admin (temporary) |
| `under_review` | Account under review for violations |
| `reported` | Account reported by other users |

**New Indexes**:
| Index Name | Fields | Type | Purpose |
|------------|--------|------|---------|
| idx_users_status | status | BTREE (partial) | Fast filtering of active users |
| idx_users_deleted_at | deleted_at | BTREE (partial) | Finding deleted users for retention cleanup |

---

### 2.3 docs/db_datamodel.md Update

**Sections to Update**:
- [x] Modified table section (users table)
- [x] Indexes section
- [x] Add new enum type documentation

**Documentation Snippet** (add to users table section):
```markdown
### 1.1 users (Modified - F092)

**New Fields (F092 - User Profile Deletion):**
- deleted_at (TIMESTAMP WITH TIME ZONE, NULLABLE) - When user requested deletion
- status (user_status ENUM, NOT NULL, DEFAULT 'active') - Account status

**Enum: user_status**
- `active` - Normal active account
- `deleted` - Soft deleted (user requested)
- `suspended` - Admin suspended
- `under_review` - Under investigation
- `reported` - Reported by other users

**New Indexes (F092):**
- idx_users_status (status) WHERE status = 'active'
- idx_users_deleted_at (deleted_at) WHERE deleted_at IS NOT NULL

**Soft Delete Behavior (F092):**
When user deletes account:
1. status = 'deleted'
2. deleted_at = CURRENT_TIMESTAMP
3. is_active = false
4. hashed_password = '' (cleared for security)
5. email = email + '_del' + YYMMDD (allows email reuse)
```

---

### 2.4 Test Database Update

#### conftest.py Changes
- [ ] Add `UserStatus` enum to test fixtures
- [ ] Update user factory to support status field
- [ ] Add fixtures for deleted user scenarios

#### Test Database Schema Validation
- [ ] Tests run successfully against new schema
- [ ] Test data creation works with new fields
- [ ] Status transitions work correctly

---

## 3. API Changes

### API Changes Required
- [x] **YES** - API endpoints will be added/modified (complete sections below)
- [ ] **NO** - No API changes

---

### 3.1 Endpoints Added/Modified

#### Endpoint 1: Delete User Account (Soft Delete)

| Attribute | Value |
|-----------|-------|
| **Method** | DELETE |
| **Backend URL** | `/api/v1/users/me/account` |
| **Frontend URL** | `/api/v1/users/me/account` |
| **Authentication** | Required |
| **Authorization** | Authenticated User (self only) |

**Request Schema**:
```json
{
  "password": "current_password_for_verification",
  "confirmation": "DELETE MY ACCOUNT"
}
```

**Response Schema (Success - 200 OK)**:
```json
{
  "success": true,
  "message": "Your account has been deleted. You will be logged out.",
  "deleted_at": "2025-12-19T10:00:00Z"
}
```

**Response Schema (Error)**:
```json
{
  "detail": "Invalid password"
}
```

**Status Codes**:
- `200 OK` - Account successfully deleted
- `400 Bad Request` - Invalid confirmation text
- `401 Unauthorized` - Not authenticated
- `403 Forbidden` - Invalid password
- `409 Conflict` - Active Stripe subscription (must cancel first)

**Business Logic**:
1. **Verify authentication** - User must be logged in
2. **Verify password** - Current password required for security
3. **Verify confirmation** - Must type "DELETE MY ACCOUNT"
4. **Check Stripe subscription** - If active, return 409 with instructions to cancel first
5. **Execute soft delete transaction**:
   - Set `status = 'deleted'`
   - Set `deleted_at = CURRENT_TIMESTAMP`
   - Set `is_active = false`
   - Clear `hashed_password = ''`
   - Modify `email = email + '_del' + YYMMDD`
   - Update all user's podcasts: `status = 'deleted'`
   - Update all podcast episodes: `status = 'deleted'`
   - Disable all schedules: `is_active = false`
   - Remove user's subscriptions to other podcasts
   - Remove other users' subscriptions to user's podcasts
   - Delete password reset tokens
   - Delete email change requests
6. **Invalidate session** - Clear NextAuth session
7. **Log audit event** - Record deletion in audit_logs
8. **Return success** - User will be redirected to login page

---

#### Endpoint 2: Get User Deletion Status (Admin)

| Attribute | Value |
|-----------|-------|
| **Method** | GET |
| **Backend URL** | `/api/v1/admin/users/{user_id}/deletion-status` |
| **Frontend URL** | `/api/v1/admin/users/{user_id}/deletion-status` |
| **Authentication** | Required |
| **Authorization** | Admin only |

**Response Schema (Success - 200 OK)**:
```json
{
  "user_id": 123,
  "email_original": "user@example.com",
  "email_current": "user@example.com_del251219",
  "status": "deleted",
  "deleted_at": "2025-12-19T10:00:00Z",
  "is_recoverable": true,
  "affected_podcasts": 3,
  "affected_episodes": 45,
  "retention_expires_at": "2026-12-19T10:00:00Z"
}
```

**Status Codes**:
- `200 OK` - Success
- `401 Unauthorized` - Not authenticated
- `403 Forbidden` - Not admin
- `404 Not Found` - User not found

---

### 3.2 Frontend/Backend URL Alignment Verification

**Verification Checklist**:
- [x] Backend URL matches frontend URL exactly
- [x] Path parameters consistent
- [x] Request/response schemas match

**URL Comparison Table**:
| Backend URL | Frontend URL | Match? |
|-------------|--------------|--------|
| /api/v1/users/me/account | /api/v1/users/me/account | ✅ |
| /api/v1/admin/users/{user_id}/deletion-status | /api/v1/admin/users/{user_id}/deletion-status | ✅ |

---

### 3.3 Query Filter Updates

**All public-facing queries must filter deleted users:**

```python
# Backend query pattern - ALWAYS filter deleted users
async def get_public_podcasts(db: AsyncSession) -> list[Podcast]:
    """Get public podcasts, excluding those from deleted users."""
    query = select(Podcast).join(User).where(
        Podcast.is_public == True,
        Podcast.status != 'deleted',
        User.status == 'active'  # F092: Exclude deleted users
    )
    return (await db.execute(query)).scalars().all()
```

**Affected queries to update**:
1. `get_public_podcasts()` - Filter out deleted user podcasts
2. `get_public_episodes()` - Filter out deleted user episodes
3. `search_podcasts()` - Exclude deleted user content
4. `get_podcast_by_id()` - Return 404 for deleted user content
5. `get_episode_by_id()` - Return 404 for deleted user content

---

### 3.4 docs/api-design.md Update

**Sections to Update**:
- [x] Endpoint list (add DELETE /users/me/account)
- [x] Endpoint documentation (full details)
- [x] Error response documentation
- [x] Authentication requirements

---

## 4. Seed Data / Configuration

### Seed Data Required
- [ ] **YES** - Seed data needed
- [x] **NO** - No seed data required (schema-only change)

---

## 5. Test Requirements

### Test Coverage Target
- **Minimum Coverage**: 85%
- **Target Coverage**: 90%+

---

### 5.1 Backend Unit Tests

**Test File**: `backend/tests/unit/services/test_user_deletion_service.py`

**Test Cases Required**:

```python
class TestUserDeletionService:
    """Unit tests for user deletion service (F092)"""

    async def test_soft_delete_user_success(self):
        """Test successful soft delete with all fields updated correctly"""
        # Arrange: Active user with podcasts and episodes
        # Act: Delete user
        # Assert:
        #   - status = 'deleted'
        #   - deleted_at is set
        #   - is_active = False
        #   - hashed_password = ''
        #   - email has _delYYMMDD suffix

    async def test_soft_delete_clears_password(self):
        """Test that hashed password is cleared on deletion"""
        # Assert: Cannot authenticate with old password after deletion

    async def test_soft_delete_modifies_email_for_reuse(self):
        """Test that email is modified with _delYYMMDD suffix"""
        # Arrange: User with email "test@example.com"
        # Act: Delete on 2025-12-19
        # Assert: email = "test@example.com_del251219"

    async def test_soft_delete_cascades_to_podcasts(self):
        """Test that all user podcasts get status='deleted'"""
        # Arrange: User with 3 podcasts (2 public, 1 private)
        # Act: Delete user
        # Assert: All 3 podcasts have status='deleted'

    async def test_soft_delete_cascades_to_episodes(self):
        """Test that all episodes in user podcasts get status='deleted'"""
        # Arrange: User with podcast containing 10 episodes
        # Act: Delete user
        # Assert: All 10 episodes have status='deleted'

    async def test_soft_delete_disables_schedules(self):
        """Test that all user schedules are disabled"""
        # Arrange: User with 2 active schedules
        # Act: Delete user
        # Assert: Both schedules have is_active=False

    async def test_soft_delete_removes_user_subscriptions(self):
        """Test that user's subscriptions to other podcasts are removed"""
        # Arrange: User subscribed to 5 other podcasts
        # Act: Delete user
        # Assert: user_podcast_subscriptions count = 0

    async def test_soft_delete_removes_subscribers_to_user_podcasts(self):
        """Test that other users' subscriptions to deleted user's podcasts are removed"""
        # Arrange: Other users subscribed to deleted user's public podcasts
        # Act: Delete user
        # Assert: Subscriptions to user's podcasts removed

    async def test_soft_delete_preserves_notifications(self):
        """Test that user notifications are preserved for audit"""
        # Assert: Notifications NOT deleted

    async def test_soft_delete_preserves_feedback(self):
        """Test that feedback submissions are preserved with user_id"""
        # Assert: Feedback submissions retain user_id reference

    async def test_soft_delete_preserves_billing(self):
        """Test that billing/invoice records are preserved"""
        # Assert: Invoices, usage_records preserved

    async def test_soft_delete_deletes_password_reset_tokens(self):
        """Test that password reset tokens are deleted"""
        # Assert: password_reset_tokens for user removed

    async def test_soft_delete_requires_correct_password(self):
        """Test that deletion fails with incorrect password"""
        # Assert: 403 Forbidden

    async def test_soft_delete_requires_confirmation_text(self):
        """Test that confirmation text must match exactly"""
        # Assert: 400 Bad Request for wrong confirmation

    async def test_soft_delete_blocked_with_active_subscription(self):
        """Test that deletion is blocked if user has active Stripe subscription"""
        # Arrange: User with status='active' Stripe subscription
        # Assert: 409 Conflict with message to cancel subscription first


class TestDeletedUserAccessControl:
    """Tests for access control of deleted user content (F092)"""

    async def test_deleted_user_cannot_login(self):
        """Test that deleted user cannot authenticate"""
        # Arrange: Soft-deleted user
        # Act: Attempt login with original email
        # Assert: 401 Unauthorized (user not found)

    async def test_deleted_user_content_returns_404(self):
        """Test that accessing deleted user's podcasts returns 404"""
        # Arrange: Soft-deleted user with podcasts
        # Act: GET /podcasts/{podcast_id} (owned by deleted user)
        # Assert: 404 Not Found

    async def test_public_podcasts_exclude_deleted_users(self):
        """Test that public podcast list excludes deleted user content"""
        # Arrange: Mix of active and deleted user public podcasts
        # Act: GET /public/podcasts
        # Assert: Only active user podcasts returned

    async def test_search_excludes_deleted_user_content(self):
        """Test that search results exclude deleted user content"""
        # Arrange: Podcast from deleted user matching search term
        # Act: Search for term
        # Assert: Deleted user's podcast not in results

    async def test_admin_can_view_deleted_users(self):
        """Test that admin can see deleted users in admin panel"""
        # Arrange: Deleted user
        # Act: Admin GET /admin/users
        # Assert: Deleted user visible with status='deleted'
```

---

### 5.2 Backend Integration Tests

**Test File**: `backend/tests/integration/api/test_user_deletion_api.py`

```python
class TestUserDeletionAPI:
    """Integration tests for user deletion endpoint (F092)"""

    async def test_delete_account_endpoint_full_flow(self, client, auth_headers):
        """Test complete deletion flow via API"""
        response = await client.delete(
            "/api/v1/users/me/account",
            json={
                "password": "correct_password",
                "confirmation": "DELETE MY ACCOUNT"
            },
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert data["success"] == True
        assert "deleted_at" in data

    async def test_delete_account_wrong_password(self, client, auth_headers):
        """Test deletion fails with wrong password"""
        response = await client.delete(
            "/api/v1/users/me/account",
            json={
                "password": "wrong_password",
                "confirmation": "DELETE MY ACCOUNT"
            },
            headers=auth_headers
        )
        assert response.status_code == 403

    async def test_delete_account_wrong_confirmation(self, client, auth_headers):
        """Test deletion fails with wrong confirmation text"""
        response = await client.delete(
            "/api/v1/users/me/account",
            json={
                "password": "correct_password",
                "confirmation": "delete my account"  # Wrong case
            },
            headers=auth_headers
        )
        assert response.status_code == 400

    async def test_delete_account_requires_auth(self, client):
        """Test deletion endpoint requires authentication"""
        response = await client.delete("/api/v1/users/me/account", json={})
        assert response.status_code == 401

    async def test_deleted_user_public_podcasts_not_visible(self, client, deleted_user_with_public_podcast):
        """Test that deleted user's public podcasts don't appear in public list"""
        response = await client.get("/api/v1/public/podcasts")
        assert response.status_code == 200
        podcasts = response.json()["podcasts"]
        podcast_ids = [p["podcast_id"] for p in podcasts]
        assert deleted_user_with_public_podcast.podcast_id not in podcast_ids
```

---

### 5.3 Frontend Unit Tests

**Test File**: `frontend/tests/unit/components/settings/DeleteAccountSection.test.tsx`

```typescript
describe('DeleteAccountSection', () => {
  it('renders delete account button', () => {
    render(<DeleteAccountSection />);
    expect(screen.getByRole('button', { name: /delete account/i })).toBeInTheDocument();
  });

  it('opens confirmation dialog when delete button clicked', async () => {
    render(<DeleteAccountSection />);
    fireEvent.click(screen.getByRole('button', { name: /delete account/i }));
    await waitFor(() => {
      expect(screen.getByText(/this action cannot be undone/i)).toBeInTheDocument();
    });
  });

  it('requires password input in confirmation dialog', async () => {
    render(<DeleteAccountSection />);
    fireEvent.click(screen.getByRole('button', { name: /delete account/i }));
    const confirmButton = screen.getByRole('button', { name: /confirm deletion/i });
    expect(confirmButton).toBeDisabled();
  });

  it('requires typing DELETE MY ACCOUNT to enable confirm', async () => {
    render(<DeleteAccountSection />);
    fireEvent.click(screen.getByRole('button', { name: /delete account/i }));

    // Type password
    const passwordInput = screen.getByLabelText(/password/i);
    fireEvent.change(passwordInput, { target: { value: 'password123' } });

    // Confirm button still disabled without confirmation text
    expect(screen.getByRole('button', { name: /confirm deletion/i })).toBeDisabled();

    // Type confirmation
    const confirmInput = screen.getByLabelText(/type delete my account/i);
    fireEvent.change(confirmInput, { target: { value: 'DELETE MY ACCOUNT' } });

    // Now enabled
    expect(screen.getByRole('button', { name: /confirm deletion/i })).toBeEnabled();
  });

  it('shows warning about data loss', async () => {
    render(<DeleteAccountSection />);
    fireEvent.click(screen.getByRole('button', { name: /delete account/i }));
    expect(screen.getByText(/you will no longer be able to log in/i)).toBeInTheDocument();
    expect(screen.getByText(/backup.*audio files/i)).toBeInTheDocument();
  });

  it('shows warning about active subscription if user has one', async () => {
    // Mock user with active subscription
    render(<DeleteAccountSection hasActiveSubscription={true} />);
    fireEvent.click(screen.getByRole('button', { name: /delete account/i }));
    expect(screen.getByText(/cancel your subscription first/i)).toBeInTheDocument();
  });
});
```

---

### 5.4 E2E Tests

**Test File**: `frontend/tests/e2e/specs/user-deletion.spec.ts`

```typescript
import { test, expect } from '@playwright/test';

test.describe('User Account Deletion (F092)', () => {
  // Create a test user for each test to avoid state pollution
  let testUserEmail: string;

  test.beforeEach(async ({ page }) => {
    // Create a unique test user for this test
    testUserEmail = `test_deletion_${Date.now()}@example.com`;
    // Register the test user via API or use existing test fixtures
  });

  test('user can access delete account option in settings', async ({ page }) => {
    await loginAsTestUser(page, testUserEmail);
    await page.goto('/dashboard/settings');

    // Scroll to danger zone
    const deleteSection = page.locator('[data-testid="delete-account-section"]');
    await expect(deleteSection).toBeVisible();
    await expect(deleteSection.getByRole('button', { name: /delete account/i })).toBeVisible();
  });

  test('delete confirmation dialog shows all warnings', async ({ page }) => {
    await loginAsTestUser(page, testUserEmail);
    await page.goto('/dashboard/settings');

    await page.click('[data-testid="delete-account-button"]');

    // Verify all warning messages
    await expect(page.getByText(/this action cannot be undone/i)).toBeVisible();
    await expect(page.getByText(/you will no longer be able to log in/i)).toBeVisible();
    await expect(page.getByText(/backup.*audio files/i)).toBeVisible();
    await expect(page.getByText(/podcasts.*will.*no longer.*accessible/i)).toBeVisible();
  });

  test('cannot delete account with wrong password', async ({ page }) => {
    await loginAsTestUser(page, testUserEmail);
    await page.goto('/dashboard/settings');

    await page.click('[data-testid="delete-account-button"]');
    await page.fill('[data-testid="delete-password-input"]', 'wrong_password');
    await page.fill('[data-testid="delete-confirmation-input"]', 'DELETE MY ACCOUNT');
    await page.click('[data-testid="confirm-delete-button"]');

    await expect(page.getByText(/invalid password/i)).toBeVisible();
  });

  test('cannot delete account without typing confirmation', async ({ page }) => {
    await loginAsTestUser(page, testUserEmail);
    await page.goto('/dashboard/settings');

    await page.click('[data-testid="delete-account-button"]');
    await page.fill('[data-testid="delete-password-input"]', 'correct_password');

    // Confirm button should be disabled
    const confirmButton = page.locator('[data-testid="confirm-delete-button"]');
    await expect(confirmButton).toBeDisabled();
  });

  test('successful account deletion redirects to login', async ({ page }) => {
    await loginAsTestUser(page, testUserEmail);
    await page.goto('/dashboard/settings');

    await page.click('[data-testid="delete-account-button"]');
    await page.fill('[data-testid="delete-password-input"]', 'test_password');
    await page.fill('[data-testid="delete-confirmation-input"]', 'DELETE MY ACCOUNT');
    await page.click('[data-testid="confirm-delete-button"]');

    // Should redirect to login page
    await expect(page).toHaveURL(/\/auth\/signin/);
    await expect(page.getByText(/account.*deleted/i)).toBeVisible();
  });

  test('deleted user cannot log in again', async ({ page }) => {
    // First delete the account
    await loginAsTestUser(page, testUserEmail);
    await page.goto('/dashboard/settings');
    await page.click('[data-testid="delete-account-button"]');
    await page.fill('[data-testid="delete-password-input"]', 'test_password');
    await page.fill('[data-testid="delete-confirmation-input"]', 'DELETE MY ACCOUNT');
    await page.click('[data-testid="confirm-delete-button"]');
    await expect(page).toHaveURL(/\/auth\/signin/);

    // Try to login again
    await page.fill('[name="email"]', testUserEmail);
    await page.fill('[name="password"]', 'test_password');
    await page.click('button[type="submit"]');

    // Should fail with error
    await expect(page.getByText(/invalid credentials|user not found/i)).toBeVisible();
  });

  test('deleted user public podcasts are not visible', async ({ page, context }) => {
    // First, create a public podcast as the test user
    await loginAsTestUser(page, testUserEmail);
    await createPublicPodcast(page, 'Test Public Podcast');
    const podcastUrl = page.url();

    // Delete the account
    await page.goto('/dashboard/settings');
    await page.click('[data-testid="delete-account-button"]');
    await page.fill('[data-testid="delete-password-input"]', 'test_password');
    await page.fill('[data-testid="delete-confirmation-input"]', 'DELETE MY ACCOUNT');
    await page.click('[data-testid="confirm-delete-button"]');

    // Open new page as anonymous user
    const newPage = await context.newPage();
    await newPage.goto(podcastUrl);

    // Should show 404
    await expect(newPage.getByText(/not found/i)).toBeVisible();
  });

  test('user with active subscription sees cancel warning', async ({ page }) => {
    // Mock user with active subscription
    await loginAsUserWithSubscription(page);
    await page.goto('/dashboard/settings');

    await page.click('[data-testid="delete-account-button"]');

    // Should show warning about subscription
    await expect(page.getByText(/cancel your subscription/i)).toBeVisible();
    await expect(page.locator('[data-testid="confirm-delete-button"]')).toBeDisabled();
  });
});
```

---

## 6. Security Considerations

### Security Requirements
- [x] **Authentication Required**: Yes - User must be logged in
- [x] **Authorization Required**: Self only (user can only delete own account)
- [x] **Input Validation**: Password verification, confirmation text
- [x] **Output Sanitization**: N/A

---

### 6.1 Input Validation

**Fields to Validate**:
| Field | Validation Rules |
|-------|------------------|
| password | Required, verified against stored hash |
| confirmation | Must exactly match "DELETE MY ACCOUNT" (case-sensitive) |

**Validation Implementation**:
```python
from pydantic import BaseModel, Field, field_validator

class DeleteAccountRequest(BaseModel):
    """Request schema for account deletion (F092)."""
    password: str = Field(..., min_length=1, description="Current password for verification")
    confirmation: str = Field(..., description="Must be exactly 'DELETE MY ACCOUNT'")

    @field_validator('confirmation')
    @classmethod
    def validate_confirmation(cls, v: str) -> str:
        if v != "DELETE MY ACCOUNT":
            raise ValueError("Confirmation must be exactly 'DELETE MY ACCOUNT'")
        return v
```

---

### 6.2 Security Checklist

- [x] **SQL Injection Prevention**: All queries use SQLAlchemy ORM
- [x] **Password Verification**: bcrypt hash comparison before deletion
- [x] **Session Invalidation**: NextAuth session cleared after deletion
- [x] **Rate Limiting**: Standard API rate limits apply
- [x] **Audit Logging**: Deletion event logged to audit_logs
- [x] **Data Retention**: All data preserved for legal compliance
- [x] **Password Cleared**: hashed_password = '' prevents future auth
- [x] **Email Modified**: Allows email reuse while preserving original

---

### 6.3 Security Scanning

**Tools to Run**:
- [ ] `bandit -r backend/` (Python security scanner)
- [ ] Manual review of password handling
- [ ] Manual review of session invalidation

**Expected Result**: No HIGH or CRITICAL severity issues

---

## 7. Performance Requirements

### Performance Targets

| Metric | Target | Measurement Method |
|--------|--------|-------------------|
| Deletion API Response | < 5s | API timing (includes cascade updates) |
| Database Transaction | < 3s | Query execution time |
| Frontend Dialog Load | < 200ms | React render time |

---

### 7.1 Database Performance

**Transaction Optimization**:
- All deletion operations in single transaction (atomicity)
- Use batch updates for podcasts/episodes instead of individual updates
- Index on `status` for efficient filtering

**Batch Update Strategy**:
```python
# Instead of iterating through each podcast/episode
# Use bulk updates for performance

# Update all user's podcasts in one query
await db.execute(
    update(Podcast)
    .where(Podcast.user_id == user_id)
    .values(status='deleted')
)

# Update all episodes in user's podcasts in one query
await db.execute(
    update(Episode)
    .where(Episode.podcast_id.in_(
        select(Podcast.podcast_id).where(Podcast.user_id == user_id)
    ))
    .values(status='deleted')
)
```

---

## 8. Implementation Details

### 8.1 Backend Implementation

**Files to Create/Modify**:

| File | Action | Description |
|------|--------|-------------|
| `backend/app/models/user.py` | Modify | Add status enum, deleted_at field |
| `backend/app/schemas/user_deletion.py` | Create | Request/response schemas |
| `backend/app/services/user_deletion_service.py` | Create | Deletion business logic |
| `backend/app/api/v1/user_profile.py` | Modify | Add DELETE endpoint |
| `backend/alembic/versions/...` | Create | Migration for new fields |

---

#### User Model Updates
```python
# backend/app/models/user.py

import enum
from sqlalchemy import Enum

class UserStatus(str, enum.Enum):
    """User account status (F092)."""
    ACTIVE = "active"
    DELETED = "deleted"
    SUSPENDED = "suspended"
    UNDER_REVIEW = "under_review"
    REPORTED = "reported"

class User(SQLAlchemyBaseUserTable[int], Base):
    # ... existing fields ...

    # F092: Soft delete fields
    deleted_at = Column(TIMESTAMP(timezone=True), nullable=True)
    status = Column(
        Enum(UserStatus, name='user_status', create_type=False),
        nullable=False,
        server_default='active'
    )
```

---

#### Deletion Service
```python
# backend/app/services/user_deletion_service.py

from datetime import datetime, timezone
from sqlalchemy import update, delete
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import User, Podcast, Episode, Schedule, UserPodcastSubscription
from app.models.user import UserStatus
from app.core.security import verify_password

class UserDeletionService:
    """Service for soft-deleting user accounts (F092)."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def soft_delete_user(self, user_id: int, password: str) -> dict:
        """
        Soft delete a user account.

        Args:
            user_id: User to delete
            password: Current password for verification

        Returns:
            Dict with success status and deletion timestamp

        Raises:
            PermissionError: If password verification fails
            ValueError: If user has active Stripe subscription
        """
        # Get user
        user = await self.db.get(User, user_id)
        if not user:
            raise ValueError("User not found")

        # Verify password
        if not verify_password(password, user.hashed_password):
            raise PermissionError("Invalid password")

        # Check for active Stripe subscription
        if user.subscription and user.subscription.status == 'active':
            raise ValueError(
                "Please cancel your subscription before deleting your account. "
                "Go to Settings > Billing to manage your subscription."
            )

        # Generate deletion timestamp
        deleted_at = datetime.now(timezone.utc)
        date_suffix = deleted_at.strftime('%y%m%d')

        # Execute soft delete in transaction
        async with self.db.begin():
            # 1. Update user record
            await self.db.execute(
                update(User)
                .where(User.id == user_id)
                .values(
                    status=UserStatus.DELETED,
                    deleted_at=deleted_at,
                    is_active=False,
                    hashed_password='',
                    email=f"{user.email}_del{date_suffix}"
                )
            )

            # 2. Update all user's podcasts
            await self.db.execute(
                update(Podcast)
                .where(Podcast.user_id == user_id)
                .values(status='deleted')
            )

            # 3. Update all episodes in user's podcasts
            user_podcast_ids = await self.db.execute(
                select(Podcast.podcast_id).where(Podcast.user_id == user_id)
            )
            podcast_ids = [p.podcast_id for p in user_podcast_ids.all()]

            if podcast_ids:
                await self.db.execute(
                    update(Episode)
                    .where(Episode.podcast_id.in_(podcast_ids))
                    .values(status='deleted')
                )

            # 4. Disable all user's schedules
            await self.db.execute(
                update(Schedule)
                .where(Schedule.user_id == user_id)
                .values(is_active=False)
            )

            # 5. Remove user's subscriptions to other podcasts
            await self.db.execute(
                delete(UserPodcastSubscription)
                .where(UserPodcastSubscription.user_id == user_id)
            )

            # 6. Remove subscriptions to user's podcasts
            if podcast_ids:
                await self.db.execute(
                    delete(UserPodcastSubscription)
                    .where(UserPodcastSubscription.podcast_id.in_(podcast_ids))
                )

            # 7. Delete password reset tokens
            await self.db.execute(
                delete(PasswordResetToken)
                .where(PasswordResetToken.user_id == user_id)
            )

            # 8. Delete email change requests
            await self.db.execute(
                delete(EmailChangeRequest)
                .where(EmailChangeRequest.user_id == user_id)
            )

        # Log audit event
        await self._log_deletion_audit(user_id, deleted_at)

        return {
            "success": True,
            "message": "Your account has been deleted. You will be logged out.",
            "deleted_at": deleted_at.isoformat()
        }

    async def _log_deletion_audit(self, user_id: int, deleted_at: datetime):
        """Log deletion to audit_logs table."""
        # Implementation depends on existing audit service
        pass
```

---

#### API Endpoint
```python
# backend/app/api/v1/user_profile.py

@router.delete(
    "/me/account",
    response_model=DeleteAccountResponse,
    summary="Delete user account (soft delete)",
    description="F092: Soft deletes user account. User data is preserved but made inaccessible.",
)
async def delete_user_account(
    request: DeleteAccountRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DeleteAccountResponse:
    """
    Soft delete the current user's account.

    F092: This is a soft delete - data is preserved for legal compliance
    but the account is disabled and content made inaccessible.
    """
    deletion_service = UserDeletionService(db)

    try:
        result = await deletion_service.soft_delete_user(
            user_id=current_user.user_id,
            password=request.password
        )
        return DeleteAccountResponse(**result)
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))
    except ValueError as e:
        if "subscription" in str(e).lower():
            raise HTTPException(status_code=409, detail=str(e))
        raise HTTPException(status_code=400, detail=str(e))
```

---

### 8.2 Frontend Implementation

**Files to Create/Modify**:

| File | Action | Description |
|------|--------|-------------|
| `frontend/components/settings/DeleteAccountSection.tsx` | Create | Delete account UI with confirmation dialog |
| `frontend/app/(dashboard)/dashboard/settings/page.tsx` | Modify | Add DeleteAccountSection component |
| `frontend/lib/api/userProfile.ts` | Modify | Add deleteAccount API function |
| `frontend/lib/hooks/useUserProfile.ts` | Modify | Add useDeleteAccount mutation hook |

---

#### DeleteAccountSection Component
```typescript
// frontend/components/settings/DeleteAccountSection.tsx
'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import { signOut } from 'next-auth/react';
import { AlertTriangle, Trash2, Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import {
  AlertDialog,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from '@/components/ui/alert-dialog';
import { useDeleteAccount } from '@/lib/hooks/useUserProfile';
import { toast } from 'sonner';

interface DeleteAccountSectionProps {
  hasActiveSubscription?: boolean;
}

export function DeleteAccountSection({ hasActiveSubscription = false }: DeleteAccountSectionProps) {
  const router = useRouter();
  const [isDialogOpen, setIsDialogOpen] = useState(false);
  const [password, setPassword] = useState('');
  const [confirmation, setConfirmation] = useState('');
  const deleteAccount = useDeleteAccount();

  const isConfirmationValid = confirmation === 'DELETE MY ACCOUNT';
  const canSubmit = password.length > 0 && isConfirmationValid && !hasActiveSubscription;

  const handleDelete = async () => {
    if (!canSubmit) return;

    try {
      await deleteAccount.mutateAsync({ password, confirmation });
      toast.success('Account deleted successfully');

      // Sign out and redirect
      await signOut({ redirect: false });
      router.push('/auth/signin?deleted=true');
    } catch (error) {
      if (error instanceof Error) {
        toast.error(error.message);
      }
    }
  };

  const handleClose = () => {
    setIsDialogOpen(false);
    setPassword('');
    setConfirmation('');
  };

  return (
    <div
      className="rounded-xl border border-red-500/30 bg-red-500/5 p-6"
      data-testid="delete-account-section"
    >
      <div className="flex items-start gap-3 mb-5">
        <div className="p-2 rounded-lg bg-red-500/10 text-red-500">
          <AlertTriangle className="w-4 h-4" />
        </div>
        <div>
          <h2 className="text-base font-semibold tracking-tight text-red-400">
            Danger Zone
          </h2>
          <p className="text-sm text-muted-foreground mt-0.5">
            Permanently delete your account and all associated data
          </p>
        </div>
      </div>

      <Button
        type="button"
        variant="destructive"
        onClick={() => setIsDialogOpen(true)}
        data-testid="delete-account-button"
        className="bg-red-600 hover:bg-red-700"
      >
        <Trash2 className="w-4 h-4 mr-2" />
        Delete Account
      </Button>

      <AlertDialog open={isDialogOpen} onOpenChange={handleClose}>
        <AlertDialogContent className="bg-card border-red-500/20">
          <AlertDialogHeader>
            <AlertDialogTitle className="text-red-400 flex items-center gap-2">
              <AlertTriangle className="w-5 h-5" />
              Delete Your Account
            </AlertDialogTitle>
            <AlertDialogDescription className="space-y-3">
              <p className="font-semibold text-foreground">
                This action cannot be undone.
              </p>

              <div className="bg-red-500/10 border border-red-500/20 rounded-lg p-3 space-y-2 text-sm">
                <p>• You will no longer be able to log in</p>
                <p>• All your podcasts and episodes will no longer be accessible</p>
                <p>• Public podcasts you created will be removed from the library</p>
                <p>• <strong>Make a local backup of any audio files</strong> before proceeding</p>
              </div>

              {hasActiveSubscription && (
                <div className="bg-amber-500/10 border border-amber-500/20 rounded-lg p-3 text-sm text-amber-400">
                  <strong>⚠️ Active Subscription Detected</strong>
                  <p className="mt-1">
                    Please cancel your subscription first before deleting your account.
                    Go to Settings → Billing to manage your subscription.
                  </p>
                </div>
              )}
            </AlertDialogDescription>
          </AlertDialogHeader>

          <div className="space-y-4 py-4">
            <div>
              <Label htmlFor="delete-password" className="text-sm">
                Enter your password to confirm
              </Label>
              <Input
                id="delete-password"
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Your current password"
                className="mt-1.5"
                data-testid="delete-password-input"
                disabled={hasActiveSubscription}
              />
            </div>

            <div>
              <Label htmlFor="delete-confirmation" className="text-sm">
                Type <span className="font-mono text-red-400">DELETE MY ACCOUNT</span> to confirm
              </Label>
              <Input
                id="delete-confirmation"
                type="text"
                value={confirmation}
                onChange={(e) => setConfirmation(e.target.value)}
                placeholder="DELETE MY ACCOUNT"
                className="mt-1.5"
                data-testid="delete-confirmation-input"
                disabled={hasActiveSubscription}
              />
            </div>
          </div>

          <AlertDialogFooter>
            <Button
              variant="ghost"
              onClick={handleClose}
              className="border-white/[0.1]"
            >
              Cancel
            </Button>
            <Button
              variant="destructive"
              onClick={handleDelete}
              disabled={!canSubmit || deleteAccount.isPending}
              data-testid="confirm-delete-button"
              className="bg-red-600 hover:bg-red-700"
            >
              {deleteAccount.isPending ? (
                <>
                  <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                  Deleting...
                </>
              ) : (
                <>
                  <Trash2 className="w-4 h-4 mr-2" />
                  Confirm Deletion
                </>
              )}
            </Button>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  );
}
```

---

#### API Client Function
```typescript
// frontend/lib/api/userProfile.ts

export interface DeleteAccountRequest {
  password: string;
  confirmation: string;
}

export interface DeleteAccountResponse {
  success: boolean;
  message: string;
  deleted_at: string;
}

export async function deleteAccount(request: DeleteAccountRequest): Promise<DeleteAccountResponse> {
  const response = await apiClient.delete('/users/me/account', {
    data: request,
  });
  return response.data;
}
```

---

#### React Query Hook
```typescript
// frontend/lib/hooks/useUserProfile.ts

import { useMutation, useQueryClient } from '@tanstack/react-query';
import { deleteAccount, DeleteAccountRequest, DeleteAccountResponse } from '@/lib/api/userProfile';

export function useDeleteAccount() {
  const queryClient = useQueryClient();

  return useMutation<DeleteAccountResponse, Error, DeleteAccountRequest>({
    mutationFn: deleteAccount,
    onSuccess: () => {
      // Invalidate all user-related queries
      queryClient.invalidateQueries({ queryKey: ['user'] });
      queryClient.invalidateQueries({ queryKey: ['profile'] });
      queryClient.invalidateQueries({ queryKey: ['preferences'] });
    },
  });
}
```

---

### 8.3 Settings Page Integration

Add the DeleteAccountSection to the settings page, after the Security section:

```typescript
// frontend/app/(dashboard)/dashboard/settings/page.tsx

import { DeleteAccountSection } from '@/components/settings/DeleteAccountSection';
import { useSubscription } from '@/lib/hooks/useSubscription';

export default function SettingsPage() {
  // ... existing code ...

  const { data: subscription } = useSubscription();
  const hasActiveSubscription = subscription?.status === 'active';

  return (
    <div className="p-6 md:p-8 space-y-6" data-testid="settings-page">
      <form onSubmit={handleSubmit} className="space-y-6">
        {/* ... existing sections ... */}

        {/* Security Section */}
        <SettingsCard className="p-6">
          {/* ... existing security content ... */}
        </SettingsCard>

        {/* F092: Delete Account Section */}
        <DeleteAccountSection hasActiveSubscription={hasActiveSubscription} />

        {/* Sticky Footer with Actions */}
        {/* ... existing footer ... */}
      </form>
      {/* ... existing dialogs ... */}
    </div>
  );
}
```

---

## 9. Rollback Plan

### Rollback Triggers
- [ ] Deployment causes production errors
- [ ] Database migration fails
- [ ] Users unable to access their accounts unexpectedly
- [ ] Critical security vulnerability discovered

---

### 9.1 Rollback Steps

**Step 1: Revert Code**
```bash
git revert <commit-sha>
git push origin main
```

**Step 2: Rollback Database Migration**
```bash
# Rollback the F092 migration
alembic downgrade -1

# Verify rollback successful
alembic current
```

**Step 3: Handle Already-Deleted Users**
```sql
-- If any users were deleted before rollback, restore their access
-- NOTE: Password cannot be restored - user must reset password

UPDATE users
SET
    is_active = true,
    email = REPLACE(email, '_del' || SUBSTRING(email FROM '_del([0-9]{6})$'), ''),
    status = 'active',
    deleted_at = NULL
WHERE status = 'deleted';

-- Restore podcasts
UPDATE podcasts SET status = 'active' WHERE status = 'deleted';

-- Restore episodes
UPDATE episodes SET status = 'active' WHERE status = 'deleted';

-- Restore schedules
UPDATE schedules SET is_active = true WHERE user_id IN (
    SELECT user_id FROM users WHERE deleted_at IS NOT NULL
);
```

**Step 4: Verify Application**
```bash
# Check application health
curl http://localhost:8000/health

# Run smoke tests
pytest tests/smoke/
```

---

### 9.2 Rollback Testing

- [ ] Rollback procedure documented above
- [ ] Rollback tested in staging environment
- [ ] Recovery SQL tested and validated
- [ ] Team notified of rollback procedure

---

## 10. Acceptance Criteria

### Functional Criteria
- [ ] User can see "Delete Account" button in settings page
- [ ] Clicking delete opens confirmation dialog with warnings
- [ ] User must enter current password to delete
- [ ] User must type "DELETE MY ACCOUNT" exactly
- [ ] Users with active subscriptions see warning and cannot delete
- [ ] After deletion, user is redirected to login page
- [ ] Deleted user cannot log in with original credentials
- [ ] Deleted user's public podcasts not visible in public library
- [ ] Deleted user's content returns 404 when accessed directly
- [ ] Admin can still view deleted user in admin panel

### Technical Criteria
- [ ] DELETE `/users/me/account` returns 200 on success
- [ ] User status changed to 'deleted' in database
- [ ] deleted_at timestamp set correctly
- [ ] hashed_password cleared (empty string)
- [ ] Email modified with _delYYMMDD suffix
- [ ] All user's podcasts status changed to 'deleted'
- [ ] All episodes status changed to 'deleted'
- [ ] All schedules disabled (is_active = false)
- [ ] User's subscriptions to others removed
- [ ] Others' subscriptions to user's podcasts removed
- [ ] Password reset tokens deleted
- [ ] Notifications and billing records preserved
- [ ] Audit log entry created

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
- [ ] DB changes documented in `docs/db_datamodel.md`
- [ ] Code comments for complex logic
- [ ] Docstrings for all public functions

### Database
- [ ] Alembic migration created and tested
- [ ] Migration rollback (`downgrade`) tested
- [ ] `docs/db_datamodel.md` updated with new fields
- [ ] Test database schema updated
- [ ] UserStatus enum properly documented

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
- [ ] Rollback procedure documented and tested

---

## Cross-References

### Related Documents
- **Implementation Prompt**: `docs/prompts/F092-backend-implementation-prompt.md`
- **Frontend Implementation Prompt**: `docs/prompts/F092-frontend-implementation-prompt.md`
- **Review Prompt**: `docs/prompts/F092-review-prompt.md`
- **Agent Launch**: `docs/prompts/F092-agent-launch.md`

### Related Features
- **Depends On**: F047 (Stripe), F070 (NextAuth), F083 (Public Library)
- **Related**: F080 (Feedback - preserved after deletion)

---

**Document End**
