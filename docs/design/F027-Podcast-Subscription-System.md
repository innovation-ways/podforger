# F027 - Podcast Subscription System

**Feature ID**: F027
**Version**: 1.0
**Last Updated**: 2025-11-10
**Status**: Design
**Author**: AI Designer Agent
**Reviewer**: TBD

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

The Podcast Subscription System allows users to subscribe to public podcasts, similar to YouTube channel subscriptions. Users can follow their favorite AI-generated podcasts, receive notifications about new episodes, and access a personalized feed of content from podcasts they follow. This feature enhances user engagement by creating a persistent relationship between users and podcast creators, enabling discovery and retention.

### Feature ID
- **ID**: F027
- **Phase**: Phase 3 - Distribution & Advanced Features
- **Priority**: HIGH
- **Effort Estimate**: Medium (2-3 days)

### Dependencies
- **Depends On**:
  - F004: Podcast Creation Wizard - Required for public podcast functionality (podcasts.is_public field exists)
  - Phase 1.2: Authentication System - Required for user authentication
  - Phase 2.2: Authentication UI - Required for protected routes
- **Blocks**: None
- **Related**:
  - F047: Payment Subscriptions - Similar UX patterns but different purpose (payment vs following)
  - Phase 3.2: Email Notifications - Can integrate with subscription notifications

### Affected Modules
Check all that apply:
- [x] Backend (Python/FastAPI)
- [x] Frontend (Next.js/React)
- [x] Database (PostgreSQL)
- [ ] TTS Service
- [ ] Task Queue / Worker (future: email notifications)
- [ ] Documentation Only

### Related Documents
- **Functional Requirements**: `docs/project_roadmap.md` (Phase 3 - Distribution & Advanced Features)
- **API Design**: `docs/api-design.md` (sections to update: Subscriptions API, Public Podcast Discovery)
- **Database Schema**: `docs/db_datamodel.md` (new table: podcast_subscriptions)

---

## 2. Database Changes

### Schema Changes Required
- [x] **YES** - Database schema will be modified (complete sections below)

---

### 2.1 Migration Details

#### Migration File
- **File Name**: `2025_11_10_1500_f027_podcast_subscriptions.py`
- **Location**: `backend/alembic/versions/`

#### Migration Description
Creates the `podcast_subscriptions` table to track user subscriptions to public podcasts. Includes indexes for fast lookups by user, podcast, and subscription date.

#### Migration SQL (upgrade)
```sql
-- Create podcast_subscriptions table
CREATE TABLE podcast_subscriptions (
    subscription_id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL,
    podcast_id INTEGER NOT NULL,
    subscribed_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    notification_enabled BOOLEAN NOT NULL DEFAULT TRUE,
    last_viewed_episode_id INTEGER,
    unsubscribed_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- Foreign keys
    CONSTRAINT fk_podcast_subscriptions_user
        FOREIGN KEY (user_id)
        REFERENCES users(user_id)
        ON DELETE CASCADE,

    CONSTRAINT fk_podcast_subscriptions_podcast
        FOREIGN KEY (podcast_id)
        REFERENCES podcasts(podcast_id)
        ON DELETE CASCADE,

    CONSTRAINT fk_podcast_subscriptions_last_episode
        FOREIGN KEY (last_viewed_episode_id)
        REFERENCES episodes(episode_id)
        ON DELETE SET NULL,

    -- Unique constraint (one subscription per user per podcast)
    CONSTRAINT uq_user_podcast_subscription
        UNIQUE(user_id, podcast_id)
);

-- Indexes for performance
CREATE INDEX idx_podcast_subscriptions_user_id
    ON podcast_subscriptions(user_id)
    WHERE unsubscribed_at IS NULL;

CREATE INDEX idx_podcast_subscriptions_podcast_id
    ON podcast_subscriptions(podcast_id)
    WHERE unsubscribed_at IS NULL;

CREATE INDEX idx_podcast_subscriptions_subscribed_at
    ON podcast_subscriptions(subscribed_at DESC);

CREATE INDEX idx_podcast_subscriptions_active
    ON podcast_subscriptions(user_id, subscribed_at DESC)
    WHERE unsubscribed_at IS NULL;

-- Trigger for updated_at
CREATE OR REPLACE FUNCTION update_podcast_subscriptions_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_update_podcast_subscriptions_updated_at
    BEFORE UPDATE ON podcast_subscriptions
    FOR EACH ROW
    EXECUTE FUNCTION update_podcast_subscriptions_updated_at();

-- Comments for documentation
COMMENT ON TABLE podcast_subscriptions IS 'User subscriptions to public podcasts (follow/unfollow tracking)';
COMMENT ON COLUMN podcast_subscriptions.notification_enabled IS 'Whether user wants email notifications for new episodes';
COMMENT ON COLUMN podcast_subscriptions.last_viewed_episode_id IS 'Last episode viewed by user (for "unread" badge)';
COMMENT ON COLUMN podcast_subscriptions.unsubscribed_at IS 'Soft delete - when user unsubscribed (NULL = active subscription)';
```

#### Migration SQL (downgrade)
```sql
-- Drop trigger and function
DROP TRIGGER IF EXISTS trigger_update_podcast_subscriptions_updated_at ON podcast_subscriptions;
DROP FUNCTION IF EXISTS update_podcast_subscriptions_updated_at();

-- Drop indexes
DROP INDEX IF EXISTS idx_podcast_subscriptions_active;
DROP INDEX IF EXISTS idx_podcast_subscriptions_subscribed_at;
DROP INDEX IF EXISTS idx_podcast_subscriptions_podcast_id;
DROP INDEX IF EXISTS idx_podcast_subscriptions_user_id;

-- Drop table
DROP TABLE IF EXISTS podcast_subscriptions;
```

#### Migration Testing Checklist
- [ ] Migration created in correct directory
- [ ] `upgrade()` function complete and tested
- [ ] `downgrade()` function complete and tested
- [ ] Migration tested: `alembic upgrade head` (no errors)
- [ ] Rollback tested: `alembic downgrade -1` (successful)
- [ ] Database state verified after migration

---

### 2.2 Schema Documentation

#### Tables Modified/Created

**Table Name**: `podcast_subscriptions`

**Action**: [x] New Table  [ ] Modified Existing

**Schema Definition**:
```sql
CREATE TABLE podcast_subscriptions (
    subscription_id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL,
    podcast_id INTEGER NOT NULL,
    subscribed_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    notification_enabled BOOLEAN NOT NULL DEFAULT TRUE,
    last_viewed_episode_id INTEGER,
    unsubscribed_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_podcast_subscriptions_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    CONSTRAINT fk_podcast_subscriptions_podcast FOREIGN KEY (podcast_id) REFERENCES podcasts(podcast_id) ON DELETE CASCADE,
    CONSTRAINT fk_podcast_subscriptions_last_episode FOREIGN KEY (last_viewed_episode_id) REFERENCES episodes(episode_id) ON DELETE SET NULL,
    CONSTRAINT uq_user_podcast_subscription UNIQUE(user_id, podcast_id)
);
```

**Fields**:
| Field Name | Type | Nullable | Default | Description |
|------------|------|----------|---------|-------------|
| subscription_id | SERIAL (INTEGER) | NO | AUTO | Primary key |
| user_id | INTEGER | NO | - | Foreign key to users table |
| podcast_id | INTEGER | NO | - | Foreign key to podcasts table |
| subscribed_at | TIMESTAMP WITH TIME ZONE | NO | CURRENT_TIMESTAMP | When user subscribed |
| notification_enabled | BOOLEAN | NO | TRUE | Email notifications for new episodes |
| last_viewed_episode_id | INTEGER | YES | NULL | Last episode viewed (for unread badges) |
| unsubscribed_at | TIMESTAMP WITH TIME ZONE | YES | NULL | Soft delete timestamp (NULL = active) |
| created_at | TIMESTAMP WITH TIME ZONE | NO | CURRENT_TIMESTAMP | Record creation timestamp |
| updated_at | TIMESTAMP WITH TIME ZONE | NO | CURRENT_TIMESTAMP | Last update timestamp (auto-updated) |

**Indexes**:
| Index Name | Fields | Type | Purpose |
|------------|--------|------|---------|
| idx_podcast_subscriptions_user_id | user_id (WHERE unsubscribed_at IS NULL) | BTREE | Fast lookup of user's subscriptions |
| idx_podcast_subscriptions_podcast_id | podcast_id (WHERE unsubscribed_at IS NULL) | BTREE | Fast subscriber count queries |
| idx_podcast_subscriptions_subscribed_at | subscribed_at DESC | BTREE | Recent subscriptions feed |
| idx_podcast_subscriptions_active | user_id, subscribed_at DESC (WHERE unsubscribed_at IS NULL) | BTREE | User's subscription timeline |

**Foreign Keys**:
| Column | References | On Delete | On Update |
|--------|------------|-----------|-----------|
| user_id | users(user_id) | CASCADE | CASCADE |
| podcast_id | podcasts(podcast_id) | CASCADE | CASCADE |
| last_viewed_episode_id | episodes(episode_id) | SET NULL | CASCADE |

**Constraints**:
| Constraint Name | Type | Definition |
|----------------|------|------------|
| uq_user_podcast_subscription | UNIQUE | (user_id, podcast_id) - One subscription per user per podcast |

---

### 2.3 docs/db_datamodel.md Update

**Sections to Update**:
- [x] Table count in header (42 → 43 tables)
- [x] New table section (podcast_subscriptions)
- [x] Indexes section (4 new indexes)
- [x] Foreign keys section (3 new foreign keys)
- [x] "Referenced By" section for users, podcasts, episodes tables

**Documentation Snippet** (copy this into db_datamodel.md):
```markdown
### Table: `podcast_subscriptions`
- **Type**: Table
- **Description**: User subscriptions to public podcasts (follow/unfollow functionality similar to YouTube channel subscriptions)

**Fields**:
| Field                   | Type                     | Nullable | Default           | Description                                 |
|-------------------------|--------------------------|----------|-------------------|---------------------------------------------|
| subscription_id         | INTEGER (PK)             | NO       | auto              | Primary key                                 |
| user_id                 | INTEGER (FK)             | NO       | -                 | Foreign key to users                        |
| podcast_id              | INTEGER (FK)             | NO       | -                 | Foreign key to podcasts                     |
| subscribed_at           | TIMESTAMP WITH TIME ZONE | NO       | CURRENT_TIMESTAMP | When user subscribed                        |
| notification_enabled    | BOOLEAN                  | NO       | true              | Email notifications for new episodes        |
| last_viewed_episode_id  | INTEGER (FK)             | YES      | NULL              | Last episode viewed (for unread indicators) |
| unsubscribed_at         | TIMESTAMP WITH TIME ZONE | YES      | NULL              | Soft delete - when unsubscribed (NULL = active) |
| created_at              | TIMESTAMP WITH TIME ZONE | NO       | CURRENT_TIMESTAMP | Record creation timestamp                   |
| updated_at              | TIMESTAMP WITH TIME ZONE | NO       | CURRENT_TIMESTAMP | Last update timestamp (auto-updated)        |

**Indexes**:
- PRIMARY KEY: `pk_podcast_subscriptions` on (subscription_id)
- UNIQUE: `uq_user_podcast_subscription` on (user_id, podcast_id)
- INDEX: `idx_podcast_subscriptions_user_id` on (user_id) WHERE unsubscribed_at IS NULL
- INDEX: `idx_podcast_subscriptions_podcast_id` on (podcast_id) WHERE unsubscribed_at IS NULL
- INDEX: `idx_podcast_subscriptions_subscribed_at` on (subscribed_at DESC)
- INDEX: `idx_podcast_subscriptions_active` on (user_id, subscribed_at DESC) WHERE unsubscribed_at IS NULL

**Constraints**:
- UNIQUE: `uq_user_podcast_subscription` - One subscription per user per podcast

**Foreign Keys**:
- user_id → users(user_id) ON DELETE CASCADE
- podcast_id → podcasts(podcast_id) ON DELETE CASCADE
- last_viewed_episode_id → episodes(episode_id) ON DELETE SET NULL

**Triggers**:
- `trigger_update_podcast_subscriptions_updated_at` - Auto-update updated_at on UPDATE

**Notes**:
- ⚠️ **Soft Delete Pattern**: unsubscribed_at tracks when user unsubscribed (NULL = active subscription)
- ⚠️ **Public Podcasts Only**: Users can only subscribe to podcasts where is_public = TRUE
- ⚠️ **Notification Management**: notification_enabled allows per-subscription notification preferences
- ⚠️ **Read Tracking**: last_viewed_episode_id enables "unread" badges for new episodes
- Partial indexes on unsubscribed_at IS NULL improve query performance for active subscriptions
```

---

### 2.4 Test Database Update

#### conftest.py Changes
- [x] Test fixtures updated to include `podcast_subscriptions` table
- [x] Test data factories created (`PodcastSubscriptionFactory`)
- [x] Database session fixtures compatible with new schema

#### Test Database Schema Validation
- [ ] Tests run successfully against new schema
- [ ] Test data creation works with new fields
- [ ] Foreign key constraints work in tests

---

## 3. API Changes

### API Changes Required
- [x] **YES** - API endpoints will be added/modified (complete sections below)

---

### 3.1 Endpoints Added/Modified

**Endpoint 1**: Subscribe to Podcast

| Attribute | Value |
|-----------|-------|
| **Method** | POST |
| **Backend URL** | `/api/v1/podcasts/{podcast_id}/subscribe` |
| **Frontend URL** | `/api/v1/podcasts/{podcast_id}/subscribe` |
| **Authentication** | Required |
| **Authorization** | Any Authenticated User |

**Path Parameters**:
```json
{
  "podcast_id": 123
}
```

**Request Schema**:
```json
{
  "notification_enabled": true
}
```

**Response Schema (Success)**:
```json
{
  "subscription_id": 456,
  "user_id": 789,
  "podcast_id": 123,
  "podcast_title": "Tech News Daily",
  "podcast_cover_image_url": "/api/v1/podcasts/123/cover",
  "subscribed_at": "2025-11-10T15:30:00Z",
  "notification_enabled": true,
  "subscriber_count": 1250
}
```

**Response Schema (Error)**:
```json
{
  "detail": "Podcast not found or not public",
  "error_code": "PODCAST_NOT_FOUND"
}
```

**Status Codes**:
- `201 Created` - Subscription created
- `200 OK` - Already subscribed (idempotent, returns existing subscription)
- `400 Bad Request` - Invalid podcast_id
- `401 Unauthorized` - Not authenticated
- `403 Forbidden` - Podcast is not public
- `404 Not Found` - Podcast does not exist

**Business Logic**:
1. Verify user is authenticated
2. Verify podcast exists and is_public = TRUE
3. Check if subscription already exists (unsubscribed_at IS NULL)
4. If exists, return existing subscription (idempotent)
5. If previously unsubscribed, reactivate by setting unsubscribed_at = NULL
6. If new, create subscription record
7. Return subscription details with subscriber count

---

**Endpoint 2**: Unsubscribe from Podcast

| Attribute | Value |
|-----------|-------|
| **Method** | DELETE |
| **Backend URL** | `/api/v1/podcasts/{podcast_id}/subscribe` |
| **Frontend URL** | `/api/v1/podcasts/{podcast_id}/subscribe` |
| **Authentication** | Required |
| **Authorization** | Any Authenticated User |

**Path Parameters**:
```json
{
  "podcast_id": 123
}
```

**Response Schema (Success)**:
```json
{
  "message": "Successfully unsubscribed from podcast",
  "podcast_id": 123,
  "unsubscribed_at": "2025-11-10T16:00:00Z"
}
```

**Response Schema (Error)**:
```json
{
  "detail": "Not subscribed to this podcast",
  "error_code": "NOT_SUBSCRIBED"
}
```

**Status Codes**:
- `200 OK` - Successfully unsubscribed
- `400 Bad Request` - Invalid podcast_id
- `401 Unauthorized` - Not authenticated
- `404 Not Found` - Not subscribed to this podcast

**Business Logic**:
1. Verify user is authenticated
2. Find active subscription (unsubscribed_at IS NULL)
3. Soft delete by setting unsubscribed_at = CURRENT_TIMESTAMP
4. Return confirmation

---

**Endpoint 3**: Get User's Subscriptions

| Attribute | Value |
|-----------|-------|
| **Method** | GET |
| **Backend URL** | `/api/v1/subscriptions` |
| **Frontend URL** | `/api/v1/subscriptions` |
| **Authentication** | Required |
| **Authorization** | Any Authenticated User |

**Query Parameters**:
```
?page=1&limit=20&sort=recent (recent|alphabetical)
```

**Response Schema (Success)**:
```json
{
  "subscriptions": [
    {
      "subscription_id": 456,
      "podcast_id": 123,
      "podcast_title": "Tech News Daily",
      "podcast_description": "Daily technology news podcast",
      "podcast_cover_image_url": "/api/v1/podcasts/123/cover",
      "owner_name": "John Doe",
      "subscribed_at": "2025-11-10T15:30:00Z",
      "notification_enabled": true,
      "unread_episode_count": 3,
      "latest_episode": {
        "episode_id": 789,
        "title": "AI Breakthrough 2025",
        "published_date": "2025-11-10T09:00:00Z"
      }
    }
  ],
  "total": 15,
  "page": 1,
  "limit": 20,
  "has_more": false
}
```

**Status Codes**:
- `200 OK` - Success
- `401 Unauthorized` - Not authenticated

**Business Logic**:
1. Verify user is authenticated
2. Query subscriptions WHERE user_id = current_user AND unsubscribed_at IS NULL
3. Join with podcasts table to get podcast details
4. Count unread episodes (episodes published after last_viewed_episode_id)
5. Paginate results
6. Return subscription list

---

**Endpoint 4**: Get Subscriber Count

| Attribute | Value |
|-----------|-------|
| **Method** | GET |
| **Backend URL** | `/api/v1/podcasts/{podcast_id}/subscribers/count` |
| **Frontend URL** | `/api/v1/podcasts/{podcast_id}/subscribers/count` |
| **Authentication** | Optional |
| **Authorization** | Public (for public podcasts) |

**Path Parameters**:
```json
{
  "podcast_id": 123
}
```

**Response Schema (Success)**:
```json
{
  "podcast_id": 123,
  "subscriber_count": 1250,
  "is_subscribed": true
}
```

**Status Codes**:
- `200 OK` - Success
- `404 Not Found` - Podcast not found or not public

**Business Logic**:
1. Verify podcast exists and is_public = TRUE
2. Count subscriptions WHERE podcast_id = X AND unsubscribed_at IS NULL
3. If user authenticated, check if current_user is subscribed
4. Return count and subscription status

---

**Endpoint 5**: Toggle Subscription Notifications

| Attribute | Value |
|-----------|-------|
| **Method** | PATCH |
| **Backend URL** | `/api/v1/subscriptions/{subscription_id}/notifications` |
| **Frontend URL** | `/api/v1/subscriptions/{subscription_id}/notifications` |
| **Authentication** | Required |
| **Authorization** | Subscription Owner |

**Path Parameters**:
```json
{
  "subscription_id": 456
}
```

**Request Schema**:
```json
{
  "notification_enabled": false
}
```

**Response Schema (Success)**:
```json
{
  "subscription_id": 456,
  "notification_enabled": false,
  "updated_at": "2025-11-10T16:30:00Z"
}
```

**Status Codes**:
- `200 OK` - Notification preference updated
- `401 Unauthorized` - Not authenticated
- `403 Forbidden` - Not the subscription owner
- `404 Not Found` - Subscription not found

**Business Logic**:
1. Verify user is authenticated
2. Find subscription by ID
3. Verify subscription belongs to current user
4. Update notification_enabled field
5. Return updated subscription

---

**Endpoint 6**: Get Subscription Feed (New Episodes)

| Attribute | Value |
|-----------|-------|
| **Method** | GET |
| **Backend URL** | `/api/v1/subscriptions/feed` |
| **Frontend URL** | `/api/v1/subscriptions/feed` |
| **Authentication** | Required |
| **Authorization** | Any Authenticated User |

**Query Parameters**:
```
?page=1&limit=20&since=2025-11-01T00:00:00Z
```

**Response Schema (Success)**:
```json
{
  "episodes": [
    {
      "episode_id": 789,
      "podcast_id": 123,
      "podcast_title": "Tech News Daily",
      "podcast_cover_image_url": "/api/v1/podcasts/123/cover",
      "episode_number": 42,
      "title": "AI Breakthrough 2025",
      "description": "Latest AI developments...",
      "audio_file_url": "/api/v1/episodes/789/audio",
      "duration_seconds": 900,
      "published_date": "2025-11-10T09:00:00Z",
      "is_new": true
    }
  ],
  "total": 45,
  "page": 1,
  "limit": 20,
  "has_more": true
}
```

**Status Codes**:
- `200 OK` - Success
- `401 Unauthorized` - Not authenticated

**Business Logic**:
1. Verify user is authenticated
2. Get all podcast IDs user is subscribed to
3. Query recent episodes from those podcasts (ORDER BY published_date DESC)
4. Mark episodes as "new" if published after last_viewed_episode_id
5. Paginate results
6. Return episode feed

---

**Endpoint 7**: Mark Episode as Viewed

| Attribute | Value |
|-----------|-------|
| **Method** | POST |
| **Backend URL** | `/api/v1/subscriptions/{subscription_id}/mark-viewed` |
| **Frontend URL** | `/api/v1/subscriptions/{subscription_id}/mark-viewed` |
| **Authentication** | Required |
| **Authorization** | Subscription Owner |

**Path Parameters**:
```json
{
  "subscription_id": 456
}
```

**Request Schema**:
```json
{
  "episode_id": 789
}
```

**Response Schema (Success)**:
```json
{
  "subscription_id": 456,
  "last_viewed_episode_id": 789,
  "updated_at": "2025-11-10T17:00:00Z"
}
```

**Status Codes**:
- `200 OK` - Last viewed episode updated
- `401 Unauthorized` - Not authenticated
- `403 Forbidden` - Not the subscription owner
- `404 Not Found` - Subscription or episode not found

**Business Logic**:
1. Verify user is authenticated
2. Find subscription by ID
3. Verify subscription belongs to current user
4. Verify episode belongs to subscribed podcast
5. Update last_viewed_episode_id
6. Return updated subscription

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
| POST /api/v1/podcasts/{podcast_id}/subscribe | POST /api/v1/podcasts/{podcast_id}/subscribe | ✅ |
| DELETE /api/v1/podcasts/{podcast_id}/subscribe | DELETE /api/v1/podcasts/{podcast_id}/subscribe | ✅ |
| GET /api/v1/subscriptions | GET /api/v1/subscriptions | ✅ |
| GET /api/v1/podcasts/{podcast_id}/subscribers/count | GET /api/v1/podcasts/{podcast_id}/subscribers/count | ✅ |
| PATCH /api/v1/subscriptions/{subscription_id}/notifications | PATCH /api/v1/subscriptions/{subscription_id}/notifications | ✅ |
| GET /api/v1/subscriptions/feed | GET /api/v1/subscriptions/feed | ✅ |
| POST /api/v1/subscriptions/{subscription_id}/mark-viewed | POST /api/v1/subscriptions/{subscription_id}/mark-viewed | ✅ |

---

### 3.3 docs/api-design.md Update

**Sections to Update**:
- [x] Endpoint list (add 7 new subscription endpoints)
- [x] Endpoint documentation (full details for each)
- [x] Request/response examples
- [x] Error response documentation
- [x] Authentication/authorization requirements

**Documentation Snippet** (copy this into api-design.md under "Subscription Management"):
```markdown
## Subscription Management API

### POST /api/v1/podcasts/{podcast_id}/subscribe

**Description**: Subscribe to a public podcast (idempotent - returns existing if already subscribed)

**Authentication**: Required (JWT token)

**Authorization**: Any authenticated user

**Path Parameters**:
- `podcast_id` (integer, required) - ID of podcast to subscribe to

**Request Body**:
```json
{
  "notification_enabled": true
}
```

**Response (201 Created / 200 OK)**:
```json
{
  "subscription_id": 456,
  "user_id": 789,
  "podcast_id": 123,
  "podcast_title": "Tech News Daily",
  "subscribed_at": "2025-11-10T15:30:00Z",
  "notification_enabled": true,
  "subscriber_count": 1250
}
```

**Errors**:
- 400: Invalid podcast_id
- 401: Not authenticated
- 403: Podcast is not public
- 404: Podcast not found

---

### DELETE /api/v1/podcasts/{podcast_id}/subscribe

**Description**: Unsubscribe from a podcast (soft delete)

**Authentication**: Required (JWT token)

**Authorization**: Any authenticated user

**Response (200 OK)**:
```json
{
  "message": "Successfully unsubscribed from podcast",
  "podcast_id": 123,
  "unsubscribed_at": "2025-11-10T16:00:00Z"
}
```

**Errors**:
- 401: Not authenticated
- 404: Not subscribed to this podcast

---

### GET /api/v1/subscriptions

**Description**: Get current user's active subscriptions with unread counts

**Authentication**: Required (JWT token)

**Query Parameters**:
- `page` (integer, default: 1) - Page number
- `limit` (integer, default: 20, max: 100) - Results per page
- `sort` (string, default: recent) - Sort order (recent|alphabetical)

**Response (200 OK)**:
```json
{
  "subscriptions": [...],
  "total": 15,
  "page": 1,
  "limit": 20,
  "has_more": false
}
```

---

### GET /api/v1/podcasts/{podcast_id}/subscribers/count

**Description**: Get subscriber count for a podcast (public endpoint)

**Authentication**: Optional

**Response (200 OK)**:
```json
{
  "podcast_id": 123,
  "subscriber_count": 1250,
  "is_subscribed": true
}
```

---

### PATCH /api/v1/subscriptions/{subscription_id}/notifications

**Description**: Toggle email notifications for a subscription

**Authentication**: Required (JWT token)

**Authorization**: Subscription owner

**Request Body**:
```json
{
  "notification_enabled": false
}
```

**Response (200 OK)**:
```json
{
  "subscription_id": 456,
  "notification_enabled": false,
  "updated_at": "2025-11-10T16:30:00Z"
}
```

---

### GET /api/v1/subscriptions/feed

**Description**: Get recent episodes from subscribed podcasts

**Authentication**: Required (JWT token)

**Query Parameters**:
- `page` (integer, default: 1)
- `limit` (integer, default: 20, max: 100)
- `since` (ISO 8601 timestamp, optional) - Only episodes after this date

**Response (200 OK)**:
```json
{
  "episodes": [...],
  "total": 45,
  "page": 1,
  "has_more": true
}
```

---

### POST /api/v1/subscriptions/{subscription_id}/mark-viewed

**Description**: Mark episode as viewed (for unread tracking)

**Authentication**: Required (JWT token)

**Request Body**:
```json
{
  "episode_id": 789
}
```

**Response (200 OK)**:
```json
{
  "subscription_id": 456,
  "last_viewed_episode_id": 789,
  "updated_at": "2025-11-10T17:00:00Z"
}
```
```

---

## 4. Seed Data / Configuration

### Seed Data Required
- [ ] **NO** - No seed data required (feature is user-driven)

---

### 4.2 Environment Variables

**New Environment Variables** (if any):

No new environment variables required for this feature. Future integration with email notifications (Phase 3.2) may require SMTP configuration.

---

## 5. Test Requirements

### Test Coverage Target
- **Minimum Coverage**: 85%
- **Target Coverage**: 90%+

---

### 5.1 Unit Tests

**Test File**: `backend/tests/unit/test_subscription_service.py`

**Test Cases Required**:

#### Test Case 1: Subscribe to Public Podcast (Happy Path)
```python
@pytest.mark.asyncio
async def test_subscribe_to_public_podcast(db_session, test_user, public_podcast):
    """Test that user can subscribe to a public podcast"""
    # Arrange
    service = SubscriptionService(db_session)

    # Act
    subscription = await service.subscribe(
        user_id=test_user.user_id,
        podcast_id=public_podcast.podcast_id,
        notification_enabled=True
    )

    # Assert
    assert subscription.user_id == test_user.user_id
    assert subscription.podcast_id == public_podcast.podcast_id
    assert subscription.notification_enabled is True
    assert subscription.unsubscribed_at is None
```

#### Test Case 2: Cannot Subscribe to Private Podcast
```python
@pytest.mark.asyncio
async def test_cannot_subscribe_to_private_podcast(db_session, test_user, private_podcast):
    """Test that user cannot subscribe to a non-public podcast"""
    # Arrange
    service = SubscriptionService(db_session)

    # Act & Assert
    with pytest.raises(PermissionError, match="Podcast is not public"):
        await service.subscribe(
            user_id=test_user.user_id,
            podcast_id=private_podcast.podcast_id
        )
```

#### Test Case 3: Subscribe is Idempotent
```python
@pytest.mark.asyncio
async def test_subscribe_idempotent(db_session, test_user, public_podcast):
    """Test that subscribing twice returns existing subscription"""
    # Arrange
    service = SubscriptionService(db_session)
    sub1 = await service.subscribe(test_user.user_id, public_podcast.podcast_id)

    # Act
    sub2 = await service.subscribe(test_user.user_id, public_podcast.podcast_id)

    # Assert
    assert sub1.subscription_id == sub2.subscription_id
```

#### Test Case 4: Resubscribe After Unsubscribe
```python
@pytest.mark.asyncio
async def test_resubscribe_after_unsubscribe(db_session, test_user, public_podcast):
    """Test that user can resubscribe after unsubscribing"""
    # Arrange
    service = SubscriptionService(db_session)
    sub1 = await service.subscribe(test_user.user_id, public_podcast.podcast_id)
    await service.unsubscribe(test_user.user_id, public_podcast.podcast_id)

    # Act
    sub2 = await service.subscribe(test_user.user_id, public_podcast.podcast_id)

    # Assert
    assert sub1.subscription_id == sub2.subscription_id
    assert sub2.unsubscribed_at is None  # Reactivated
```

**Additional Test Cases**:
- [x] Test subscribe with valid input (happy path)
- [x] Test subscribe to non-existent podcast (404)
- [x] Test subscribe to private podcast (403)
- [x] Test subscribe idempotent behavior
- [x] Test unsubscribe sets soft delete timestamp
- [x] Test cannot unsubscribe if not subscribed
- [x] Test get user subscriptions pagination
- [x] Test get subscriber count
- [x] Test toggle notification preferences
- [x] Test subscription feed with unread episodes
- [x] Test mark episode as viewed
- [x] Test unread count calculation
- [x] Test resubscribe after unsubscribe

**Total Unit Tests**: ~40 tests

---

### 5.2 Integration Tests

**Test File**: `backend/tests/integration/test_subscription_api.py`

**Test Cases Required**:
- [x] POST /api/v1/podcasts/{id}/subscribe - Success (201)
- [x] POST /api/v1/podcasts/{id}/subscribe - Already subscribed (200)
- [x] POST /api/v1/podcasts/{id}/subscribe - Podcast not public (403)
- [x] POST /api/v1/podcasts/{id}/subscribe - Unauthorized (401)
- [x] DELETE /api/v1/podcasts/{id}/subscribe - Success (200)
- [x] DELETE /api/v1/podcasts/{id}/subscribe - Not subscribed (404)
- [x] GET /api/v1/subscriptions - Returns user's subscriptions (200)
- [x] GET /api/v1/subscriptions - Pagination works
- [x] GET /api/v1/podcasts/{id}/subscribers/count - Returns count (200)
- [x] PATCH /api/v1/subscriptions/{id}/notifications - Toggle notifications (200)
- [x] GET /api/v1/subscriptions/feed - Returns recent episodes (200)
- [x] POST /api/v1/subscriptions/{id}/mark-viewed - Updates last viewed (200)
- [x] Authorization checks (403 when accessing other user's subscription)

**Total Integration Tests**: ~20 tests

---

### 5.3 Frontend Tests (if applicable)

**Test Files**:
- `frontend/tests/components/SubscribeButton.test.tsx`
- `frontend/tests/pages/Subscriptions.test.tsx`

**Test Cases Required**:
- [x] SubscribeButton renders correctly
- [x] Click subscribe makes API call
- [x] Click unsubscribe makes API call
- [x] Button shows correct state (subscribed/unsubscribed)
- [x] Subscriptions page displays user's subscriptions
- [x] Subscription feed shows recent episodes
- [x] Unread badge displays correctly
- [x] Notification toggle works

**Total Frontend Tests**: ~15 tests

---

### 5.4 E2E Tests

**Test File**: `frontend/e2e/subscriptions.spec.ts`

**User Flow to Test**:
1. User logs in
2. User browses public podcasts
3. User clicks "Subscribe" button on podcast detail page
4. User navigates to "My Subscriptions" page
5. User sees subscribed podcast in list
6. User clicks "Unsubscribe"
7. User confirms podcast removed from subscriptions

**Total E2E Tests**: ~5 tests

---

## 6. Security Considerations

### Security Requirements
- [x] **Authentication Required**: Yes (all endpoints except GET subscriber count)
- [x] **Authorization Required**: User can only manage their own subscriptions
- [x] **Input Validation**: Validate podcast_id, subscription_id, episode_id
- [x] **Output Sanitization**: Sanitize podcast titles and descriptions in responses

---

### 6.1 Input Validation

**Fields to Validate**:
| Field | Validation Rules |
|-------|------------------|
| podcast_id | Must be positive integer, must exist, must be public |
| subscription_id | Must be positive integer, must belong to authenticated user |
| episode_id | Must be positive integer, must belong to subscribed podcast |
| notification_enabled | Must be boolean |
| page | Must be positive integer, max 1000 |
| limit | Must be positive integer, max 100 |

**Validation Implementation**:
```python
from pydantic import BaseModel, Field, validator

class SubscribeRequest(BaseModel):
    notification_enabled: bool = Field(default=True)

class SubscriptionsQuery(BaseModel):
    page: int = Field(default=1, ge=1, le=1000)
    limit: int = Field(default=20, ge=1, le=100)
    sort: str = Field(default="recent", pattern="^(recent|alphabetical)$")

class MarkViewedRequest(BaseModel):
    episode_id: int = Field(..., gt=0)
```

---

### 6.2 Security Checklist

- [x] **SQL Injection Prevention**: All queries use SQLAlchemy ORM (no raw SQL)
- [x] **XSS Prevention**: Pydantic validation sanitizes all inputs
- [x] **CSRF Prevention**: JWT tokens used (stateless)
- [x] **Authentication**: JWT tokens validated on protected endpoints
- [x] **Authorization**: Verify user owns subscription before updates
- [x] **Secrets Management**: No secrets required for this feature
- [x] **Rate Limiting**: Standard API rate limits apply (60 req/min per user)
- [x] **HTTPS Only**: All API calls over HTTPS in production

**Additional Security Measures**:
- Prevent users from subscribing to their own podcasts
- Prevent users from accessing other users' subscriptions
- Only allow subscriptions to public podcasts (is_public = TRUE)
- Soft delete pattern prevents data loss from accidental unsubscribes

---

### 6.3 Security Scanning

**Tools to Run**:
- [x] `bandit -r backend/app/` (Python security scanner)
- [x] `npm audit` (Frontend dependency vulnerabilities)
- [x] Manual review of authentication/authorization logic

**Expected Result**: No HIGH or CRITICAL severity issues

---

## 7. Performance Requirements

### Performance Targets

| Metric | Target | Measurement Method |
|--------|--------|-------------------|
| Subscribe API Response Time (p95) | < 200ms | API monitoring |
| Get Subscriptions API Response Time (p95) | < 300ms | API monitoring |
| Subscription Feed API Response Time (p95) | < 500ms | API monitoring |
| Database Query Time | < 100ms | Query EXPLAIN |
| Page Load Time (Subscriptions Page) | < 2s | Lighthouse |

---

### 7.1 Database Performance

**Query Optimization**:
- [x] Partial indexes on active subscriptions (WHERE unsubscribed_at IS NULL)
- [x] Composite index on (user_id, subscribed_at DESC) for fast user subscription lookup
- [x] Index on podcast_id for fast subscriber count aggregation
- [x] No N+1 queries (use joins for podcast details)

**Example Optimized Query**:
```sql
-- GOOD: Single query with join and partial index
SELECT
    s.*,
    p.title as podcast_title,
    p.cover_image,
    u.first_name || ' ' || u.last_name as owner_name,
    COUNT(e.episode_id) FILTER (WHERE e.published_date > s.last_viewed_episode_id) as unread_count
FROM podcast_subscriptions s
JOIN podcasts p ON p.podcast_id = s.podcast_id
JOIN users u ON u.user_id = p.user_id
LEFT JOIN episodes e ON e.podcast_id = s.podcast_id
WHERE s.user_id = $1
  AND s.unsubscribed_at IS NULL
GROUP BY s.subscription_id, p.podcast_id, u.user_id
ORDER BY s.subscribed_at DESC
LIMIT 20;
-- Uses idx_podcast_subscriptions_active

-- BAD: N+1 query
-- SELECT * FROM podcast_subscriptions WHERE user_id = $1;
-- (then for each subscription: SELECT * FROM podcasts WHERE podcast_id = ?)
```

**Subscriber Count Query**:
```sql
-- GOOD: Uses partial index
SELECT COUNT(*)
FROM podcast_subscriptions
WHERE podcast_id = $1
  AND unsubscribed_at IS NULL;
-- Uses idx_podcast_subscriptions_podcast_id (partial index)
```

---

### 7.2 Caching Strategy

**Caching Needed**: [x] Yes

**Cache Implementation**:
| Data | Cache Type | TTL | Invalidation Strategy |
|------|------------|-----|----------------------|
| Subscriber count | Redis | 5 min | On subscribe/unsubscribe |
| User subscription list | Redis | 2 min | On subscribe/unsubscribe |
| Subscription feed | Redis | 1 min | On new episode published |

**Cache Key Patterns**:
```
subscriptions:user:{user_id}:list
subscriptions:podcast:{podcast_id}:count
subscriptions:user:{user_id}:feed:{page}
```

---

## 8. Implementation Details

### 8.1 Backend Implementation

**Files to Create/Modify**:
- `backend/app/models/podcast_subscription.py` - SQLAlchemy model
- `backend/app/schemas/subscription.py` - Pydantic schemas
- `backend/app/services/subscription_service.py` - Business logic
- `backend/app/api/v1/subscriptions.py` - API endpoints
- `backend/alembic/versions/2025_11_10_1500_f027_podcast_subscriptions.py` - Migration

**Key Functions/Classes**:

#### PodcastSubscription Model
```python
from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Index
from sqlalchemy.orm import relationship
from backend.app.core.database import Base
from datetime import datetime

class PodcastSubscription(Base):
    """User subscription to a public podcast"""

    __tablename__ = "podcast_subscriptions"

    subscription_id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False)
    podcast_id = Column(Integer, ForeignKey("podcasts.podcast_id", ondelete="CASCADE"), nullable=False)
    subscribed_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    notification_enabled = Column(Boolean, nullable=False, default=True)
    last_viewed_episode_id = Column(Integer, ForeignKey("episodes.episode_id", ondelete="SET NULL"), nullable=True)
    unsubscribed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="subscriptions")
    podcast = relationship("Podcast", back_populates="subscribers")
    last_viewed_episode = relationship("Episode")

    # Indexes defined in migration
    __table_args__ = (
        Index('idx_podcast_subscriptions_user_id', 'user_id', postgresql_where=(unsubscribed_at.is_(None))),
        Index('idx_podcast_subscriptions_podcast_id', 'podcast_id', postgresql_where=(unsubscribed_at.is_(None))),
        Index('idx_podcast_subscriptions_active', 'user_id', 'subscribed_at', postgresql_where=(unsubscribed_at.is_(None))),
    )

    @property
    def is_active(self) -> bool:
        """Check if subscription is active"""
        return self.unsubscribed_at is None
```

#### SubscriptionService
```python
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from backend.app.models.podcast_subscription import PodcastSubscription
from backend.app.models.podcast import Podcast
from backend.app.models.episode import Episode
import structlog

logger = structlog.get_logger()

class SubscriptionService:
    """Service for managing podcast subscriptions"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def subscribe(
        self,
        user_id: int,
        podcast_id: int,
        notification_enabled: bool = True
    ) -> PodcastSubscription:
        """
        Subscribe user to a public podcast

        Args:
            user_id: User ID
            podcast_id: Podcast ID
            notification_enabled: Enable email notifications

        Returns:
            PodcastSubscription object

        Raises:
            PermissionError: If podcast is not public
            ValueError: If podcast does not exist
        """
        # Verify podcast exists and is public
        podcast = await self.db.get(Podcast, podcast_id)
        if not podcast:
            raise ValueError(f"Podcast {podcast_id} not found")
        if not podcast.is_public:
            raise PermissionError("Podcast is not public")

        # Check if already subscribed
        stmt = select(PodcastSubscription).where(
            and_(
                PodcastSubscription.user_id == user_id,
                PodcastSubscription.podcast_id == podcast_id
            )
        )
        existing_sub = (await self.db.execute(stmt)).scalar_one_or_none()

        if existing_sub:
            # Reactivate if previously unsubscribed
            if existing_sub.unsubscribed_at:
                existing_sub.unsubscribed_at = None
                existing_sub.notification_enabled = notification_enabled
                await self.db.commit()
                await self.db.refresh(existing_sub)
                logger.info(
                    "podcast_resubscribed",
                    user_id=user_id,
                    podcast_id=podcast_id,
                    subscription_id=existing_sub.subscription_id
                )
            return existing_sub

        # Create new subscription
        subscription = PodcastSubscription(
            user_id=user_id,
            podcast_id=podcast_id,
            notification_enabled=notification_enabled
        )
        self.db.add(subscription)
        await self.db.commit()
        await self.db.refresh(subscription)

        logger.info(
            "podcast_subscribed",
            user_id=user_id,
            podcast_id=podcast_id,
            subscription_id=subscription.subscription_id
        )

        return subscription

    async def unsubscribe(
        self,
        user_id: int,
        podcast_id: int
    ) -> None:
        """
        Unsubscribe user from podcast (soft delete)

        Args:
            user_id: User ID
            podcast_id: Podcast ID

        Raises:
            ValueError: If not subscribed
        """
        stmt = select(PodcastSubscription).where(
            and_(
                PodcastSubscription.user_id == user_id,
                PodcastSubscription.podcast_id == podcast_id,
                PodcastSubscription.unsubscribed_at.is_(None)
            )
        )
        subscription = (await self.db.execute(stmt)).scalar_one_or_none()

        if not subscription:
            raise ValueError("Not subscribed to this podcast")

        subscription.unsubscribed_at = datetime.utcnow()
        await self.db.commit()

        logger.info(
            "podcast_unsubscribed",
            user_id=user_id,
            podcast_id=podcast_id,
            subscription_id=subscription.subscription_id
        )

    async def get_user_subscriptions(
        self,
        user_id: int,
        page: int = 1,
        limit: int = 20,
        sort: str = "recent"
    ) -> dict:
        """
        Get user's active subscriptions with unread counts

        Args:
            user_id: User ID
            page: Page number (1-indexed)
            limit: Results per page
            sort: Sort order (recent|alphabetical)

        Returns:
            Dict with subscriptions list, total, pagination info
        """
        offset = (page - 1) * limit

        # Count total subscriptions
        count_stmt = select(func.count(PodcastSubscription.subscription_id)).where(
            and_(
                PodcastSubscription.user_id == user_id,
                PodcastSubscription.unsubscribed_at.is_(None)
            )
        )
        total = (await self.db.execute(count_stmt)).scalar()

        # Get subscriptions with podcast details
        order_by = (
            PodcastSubscription.subscribed_at.desc() if sort == "recent"
            else Podcast.title.asc()
        )

        stmt = (
            select(PodcastSubscription)
            .join(Podcast)
            .where(
                and_(
                    PodcastSubscription.user_id == user_id,
                    PodcastSubscription.unsubscribed_at.is_(None)
                )
            )
            .order_by(order_by)
            .limit(limit)
            .offset(offset)
        )

        subscriptions = (await self.db.execute(stmt)).scalars().all()

        return {
            "subscriptions": subscriptions,
            "total": total,
            "page": page,
            "limit": limit,
            "has_more": offset + limit < total
        }

    async def get_subscriber_count(
        self,
        podcast_id: int
    ) -> int:
        """
        Get subscriber count for a podcast

        Args:
            podcast_id: Podcast ID

        Returns:
            Number of active subscribers
        """
        stmt = select(func.count(PodcastSubscription.subscription_id)).where(
            and_(
                PodcastSubscription.podcast_id == podcast_id,
                PodcastSubscription.unsubscribed_at.is_(None)
            )
        )
        count = (await self.db.execute(stmt)).scalar()
        return count or 0
```

---

### 8.2 Frontend Implementation

**Files to Create/Modify**:
- `frontend/components/SubscribeButton.tsx` - Subscribe/Unsubscribe button
- `frontend/app/subscriptions/page.tsx` - My Subscriptions page
- `frontend/app/subscriptions/feed/page.tsx` - Subscription feed page
- `frontend/lib/api/subscriptions.ts` - API client functions
- `frontend/types/subscription.ts` - TypeScript types

**Key Components**:

#### SubscribeButton Component
```typescript
'use client';

import { useState } from 'react';
import { Button } from '@/components/ui/button';
import { useAuth } from '@/hooks/useAuth';
import { toast } from 'sonner';
import { subscribeToPodcast, unsubscribeFromPodcast } from '@/lib/api/subscriptions';

interface SubscribeButtonProps {
  podcastId: number;
  isSubscribed: boolean;
  subscriberCount: number;
  onSubscriptionChange?: (isSubscribed: boolean, newCount: number) => void;
}

export function SubscribeButton({
  podcastId,
  isSubscribed: initialSubscribed,
  subscriberCount: initialCount,
  onSubscriptionChange
}: SubscribeButtonProps) {
  const { user } = useAuth();
  const [isSubscribed, setIsSubscribed] = useState(initialSubscribed);
  const [subscriberCount, setSubscriberCount] = useState(initialCount);
  const [isLoading, setIsLoading] = useState(false);

  const handleToggleSubscription = async () => {
    if (!user) {
      toast.error('Please log in to subscribe');
      return;
    }

    setIsLoading(true);

    try {
      if (isSubscribed) {
        await unsubscribeFromPodcast(podcastId);
        setIsSubscribed(false);
        setSubscriberCount(prev => prev - 1);
        toast.success('Unsubscribed from podcast');
      } else {
        const result = await subscribeToPodcast(podcastId, { notification_enabled: true });
        setIsSubscribed(true);
        setSubscriberCount(result.subscriber_count);
        toast.success('Subscribed to podcast');
      }

      onSubscriptionChange?.(isSubscribed, subscriberCount);
    } catch (error) {
      toast.error(
        error instanceof Error ? error.message : 'Failed to update subscription'
      );
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="flex items-center gap-2">
      <Button
        onClick={handleToggleSubscription}
        disabled={isLoading}
        variant={isSubscribed ? 'outline' : 'default'}
      >
        {isLoading ? 'Loading...' : isSubscribed ? 'Subscribed' : 'Subscribe'}
      </Button>
      <span className="text-sm text-gray-600">
        {subscriberCount.toLocaleString()} {subscriberCount === 1 ? 'subscriber' : 'subscribers'}
      </span>
    </div>
  );
}
```

#### Subscriptions API Client
```typescript
// frontend/lib/api/subscriptions.ts
import { apiClient } from './client';

export interface Subscription {
  subscription_id: number;
  podcast_id: number;
  podcast_title: string;
  podcast_description: string;
  podcast_cover_image_url: string;
  owner_name: string;
  subscribed_at: string;
  notification_enabled: boolean;
  unread_episode_count: number;
  latest_episode?: {
    episode_id: number;
    title: string;
    published_date: string;
  };
}

export interface SubscriptionsResponse {
  subscriptions: Subscription[];
  total: number;
  page: number;
  limit: number;
  has_more: boolean;
}

export async function subscribeToPodcast(
  podcastId: number,
  options?: { notification_enabled?: boolean }
) {
  const response = await apiClient.post(`/podcasts/${podcastId}/subscribe`, {
    notification_enabled: options?.notification_enabled ?? true
  });
  return response.data;
}

export async function unsubscribeFromPodcast(podcastId: number) {
  const response = await apiClient.delete(`/podcasts/${podcastId}/subscribe`);
  return response.data;
}

export async function getUserSubscriptions(
  page: number = 1,
  limit: number = 20,
  sort: 'recent' | 'alphabetical' = 'recent'
): Promise<SubscriptionsResponse> {
  const response = await apiClient.get('/subscriptions', {
    params: { page, limit, sort }
  });
  return response.data;
}

export async function getSubscriberCount(podcastId: number) {
  const response = await apiClient.get(`/podcasts/${podcastId}/subscribers/count`);
  return response.data;
}

export async function toggleSubscriptionNotifications(
  subscriptionId: number,
  notificationEnabled: boolean
) {
  const response = await apiClient.patch(
    `/subscriptions/${subscriptionId}/notifications`,
    { notification_enabled: notificationEnabled }
  );
  return response.data;
}

export async function getSubscriptionFeed(
  page: number = 1,
  limit: number = 20,
  since?: string
) {
  const response = await apiClient.get('/subscriptions/feed', {
    params: { page, limit, since }
  });
  return response.data;
}

export async function markEpisodeViewed(subscriptionId: number, episodeId: number) {
  const response = await apiClient.post(
    `/subscriptions/${subscriptionId}/mark-viewed`,
    { episode_id: episodeId }
  );
  return response.data;
}
```

---

### 8.3 TDD Implementation Workflow

Follow strict **RED-GREEN-REFACTOR** cycle:

**Step 1: RED (Write Failing Test)**
```python
@pytest.mark.asyncio
async def test_subscribe_to_public_podcast(db_session, test_user, public_podcast):
    """Test that user can subscribe to a public podcast"""
    service = SubscriptionService(db_session)

    subscription = await service.subscribe(
        user_id=test_user.user_id,
        podcast_id=public_podcast.podcast_id
    )

    assert subscription.user_id == test_user.user_id
    assert subscription.podcast_id == public_podcast.podcast_id
    # Test fails - subscribe() doesn't exist yet
```

**Step 2: GREEN (Minimal Code to Pass)**
```python
async def subscribe(self, user_id: int, podcast_id: int) -> PodcastSubscription:
    subscription = PodcastSubscription(user_id=user_id, podcast_id=podcast_id)
    self.db.add(subscription)
    await self.db.commit()
    return subscription
    # Test passes with minimal implementation
```

**Step 3: REFACTOR (Improve Code)**
```python
async def subscribe(self, user_id: int, podcast_id: int, notification_enabled: bool = True) -> PodcastSubscription:
    # Add validation, error handling, idempotency
    podcast = await self.db.get(Podcast, podcast_id)
    if not podcast:
        raise ValueError(f"Podcast {podcast_id} not found")
    if not podcast.is_public:
        raise PermissionError("Podcast is not public")

    # Check existing subscription...
    # Test still passes with improved code
```

---

## 9. Rollback Plan

### Rollback Triggers
Rollback should be initiated if:
- [x] Deployment causes production errors
- [x] Database migration fails
- [x] Performance degrades significantly (subscriber count queries > 500ms)
- [x] Security vulnerability discovered

---

### 9.1 Rollback Steps

**Step 1: Revert Code**
```bash
git revert <commit-sha>
git push origin main
```

**Step 2: Rollback Database Migration**
```bash
# Rollback one migration
alembic downgrade -1

# Verify rollback successful
alembic current

# Verify table dropped
psql -d podforger -c "\dt podcast_subscriptions"
# Should return: relation "podcast_subscriptions" does not exist
```

**Step 3: Clear Cache (if applicable)**
```bash
# Clear Redis cache for subscription data
redis-cli --scan --pattern "subscriptions:*" | xargs redis-cli DEL
```

**Step 4: Verify Application**
```bash
# Check application health
curl http://localhost:8000/health

# Verify old endpoints still work
curl -H "Authorization: Bearer <token>" http://localhost:8000/api/v1/podcasts
```

**Step 5: Monitor Logs**
```bash
# Check for errors after rollback
tail -f logs/app.log | grep ERROR
```

---

### 9.2 Rollback Testing

- [x] Rollback procedure documented above
- [ ] Rollback tested in staging environment
- [ ] Rollback script created (if complex): Not required (simple Alembic downgrade)
- [ ] Team notified of rollback procedure

---

## 10. Acceptance Criteria

All criteria must be met for feature to be considered complete:

### Functional Criteria
- [ ] User can subscribe to a public podcast
- [ ] User can unsubscribe from a podcast
- [ ] User can view list of subscribed podcasts
- [ ] User can see subscriber count on podcast page
- [ ] User can toggle email notifications for subscriptions
- [ ] User can view feed of recent episodes from subscribed podcasts
- [ ] User sees "unread" badges for new episodes
- [ ] Subscribe button shows correct state (subscribed/unsubscribed)
- [ ] Error messages displayed for invalid actions (e.g., subscribing to private podcast)
- [ ] Success messages displayed on subscription actions
- [ ] Feature works on desktop browsers (Chrome, Firefox, Safari)
- [ ] Feature works on mobile browsers (iOS Safari, Chrome Android)

### Technical Criteria
- [ ] All API endpoints return correct status codes
- [ ] Database schema matches design (podcast_subscriptions table created)
- [ ] All indexes created and optimized
- [ ] No console errors or warnings
- [ ] No security vulnerabilities (bandit scan clean)
- [ ] Performance targets met (API response < 500ms p95)
- [ ] Subscriber count queries use partial indexes
- [ ] No N+1 queries in subscription list

### Testing Criteria
- [ ] All unit tests pass (~40 tests)
- [ ] All integration tests pass (~20 tests)
- [ ] All frontend tests pass (~15 tests)
- [ ] All E2E tests pass (~5 tests)
- [ ] Test coverage ≥ 85%
- [ ] Manual testing completed

---

## 11. Definition of Done

All items must be checked before feature is considered DONE:

### Code Quality ✅
- [ ] TDD followed (tests written before implementation)
- [ ] All tests pass (100% pass rate, ~80 total tests)
- [ ] Test coverage ≥ 85% (verified with coverage report)
- [ ] No linting errors (`ruff check` passes)
- [ ] No type errors (`mypy` passes)
- [ ] No security vulnerabilities (`bandit` scan clean)

### Documentation ✅
- [ ] This design document complete
- [ ] API changes documented in `docs/api-design.md` (7 new endpoints)
- [ ] DB changes documented in `docs/db_datamodel.md` (podcast_subscriptions table)
- [ ] `CLAUDE.md` updated (if new patterns introduced): Not required for this feature
- [ ] Code comments added for complex logic (soft delete, idempotency)
- [ ] Docstrings added for all public functions

### Database ✅
- [ ] Alembic migration created and tested (`2025_11_10_1500_f027_podcast_subscriptions.py`)
- [ ] Migration rollback (`downgrade`) tested
- [ ] `docs/db_datamodel.md` updated with new schema
- [ ] Test database schema updated
- [ ] Seed data created and tested: N/A (user-driven feature)

### API Alignment ✅
- [ ] Backend endpoints match frontend calls (verified with URL comparison table)
- [ ] `docs/api-design.md` documents all endpoints (7 endpoints)
- [ ] Request/response schemas match
- [ ] OpenAPI schema validated (FastAPI auto-generated)

### Code Review ✅
- [ ] Implementation report generated
- [ ] Code review report generated
- [ ] Code review PASSED (zero CRITICAL, zero HIGH issues)
- [ ] All review issues resolved

### Deployment Ready ✅
- [ ] Feature works locally
- [ ] Feature works in test environment
- [ ] Rollback procedure documented and tested
- [ ] Performance requirements met (< 500ms API response)
- [ ] Security requirements met (authentication, authorization, input validation)

---

## Cross-References

### Related Documents
- **Implementation Prompt**: `docs/prompts/F027-implementation-prompt.md`
- **Review Prompt**: `docs/prompts/F027-review-prompt.md`
- **Agent Launch**: `docs/prompts/F027-agent-launch.md`
- **Implementation Report**: `docs/reports/F027-implementation-report.md` (generated after implementation)
- **Code Review Report**: `docs/reports/F027-code-review-report.md` (generated after review)

### Related Features
- **Depends On**:
  - F004: Podcast Creation Wizard (is_public field)
  - Phase 1.2: Authentication System
  - Phase 2.2: Authentication UI
- **Blocks**: None
- **Related**:
  - F047: Payment Subscriptions (similar UX, different purpose)
  - Phase 3.2: Email Notifications (future integration)

### Pull Request
- **PR Number**: TBD
- **Git Branch**: `feature/F027-podcast-subscription-system`
- **Git Commits**: TBD

---

**Document End**
