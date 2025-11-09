# F041-Part1 - Podcast Recommendations: Listening History & Subscriptions

**Feature ID**: F041-Part1
**Version**: 1.0
**Last Updated**: 2025-11-09
**Status**: Design
**Author**: Claude (AI Technical Writer)
**Reviewer**: [Pending]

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

Part 1 of the Podcast Recommendations feature establishes the foundation for personalized recommendations by implementing listening history tracking and subscription management. This enables the system to understand user behavior, preferences, and engagement patterns - critical data for the recommendation engine (Part 2).

**Key Capabilities**:
- Track when users listen to episodes (duration, completion rate)
- Manage podcast subscriptions (subscribe/unsubscribe with notifications)
- Record user interactions with podcasts (like, dislike, dismiss)
- Provide listening history API for user dashboard
- Store data efficiently for fast recommendation queries

**Why This Matters**: Without listening history data, recommendation algorithms cannot learn user preferences. This part creates the data foundation that makes personalized recommendations possible.

### Feature ID
- **ID**: F041-Part1
- **Parent Feature**: F041 - Podcast Recommendations
- **Phase**: Phase 2 Completion
- **Priority**: HIGH
- **Effort Estimate**: Medium (3-4 days)

### Dependencies
- **Depends On**:
  - F020 (Complete Phase 2 API Integration) - Backend API must be operational
  - Database schema baseline (current 42 tables)
- **Blocks**:
  - F041-Part2 (Recommendation Engine) - Cannot compute recommendations without listening history
  - F041-Part3 (Frontend Integration) - Cannot display history/subscriptions without this data layer

### Affected Modules
- [x] Backend (Python/FastAPI)
- [x] Database (PostgreSQL)
- [ ] Frontend (Next.js/React) - Minimal (API client only)
- [ ] TTS Service
- [x] Task Queue / Worker - Background job for analytics
- [ ] Documentation Only

### Related Documents
- **Functional Requirements**: `docs/design/Future_Enhancements_Phase2_overview.md`
- **API Design**: `docs/api-design.md` (will add Listening History section)
- **Database Schema**: `docs/db_datamodel.md` (will add 3 new tables)
- **Parent Feature**: `docs/design/F041-Podcast-Recommendations-Overview.md` (to be created)

---

## 2. Database Changes

### Schema Changes Required
- [x] **YES** - Database schema will be modified (3 new tables, 3 indexes)
- [ ] **NO** - No database changes

---

### 2.1 Migration Details

#### Migration File
- **File Name**: `2025_11_09_1400_f041_part1_listening_history.py`
- **Location**: `backend/alembic/versions/`

#### Migration Description
Creates three new tables for tracking user listening behavior, podcast subscriptions, and user interactions with podcasts. Adds indexes for fast querying of recommendations data.

#### Migration SQL (upgrade)
```sql
-- listening_events table: Track when users listen to episodes
CREATE TABLE listening_events (
    listening_event_id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL,
    podcast_id INTEGER NOT NULL,
    episode_id INTEGER NOT NULL,
    listen_date TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    duration_seconds INTEGER NOT NULL CHECK (duration_seconds >= 0),
    completion_rate NUMERIC(5,2) CHECK (completion_rate >= 0 AND completion_rate <= 100),
    device_type VARCHAR(50),
    created_date TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    CONSTRAINT fk_listening_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    CONSTRAINT fk_listening_podcast FOREIGN KEY (podcast_id) REFERENCES podcasts(podcast_id) ON DELETE CASCADE,
    CONSTRAINT fk_listening_episode FOREIGN KEY (episode_id) REFERENCES episodes(episode_id) ON DELETE CASCADE
);

-- Indexes for listening_events
CREATE INDEX idx_listening_events_user_id ON listening_events(user_id);
CREATE INDEX idx_listening_events_podcast_id ON listening_events(podcast_id);
CREATE INDEX idx_listening_events_episode_id ON listening_events(episode_id);
CREATE INDEX idx_listening_events_listen_date ON listening_events(listen_date DESC);
CREATE INDEX idx_listening_events_user_listen_date ON listening_events(user_id, listen_date DESC);

-- user_subscriptions table: Track podcast subscriptions
CREATE TABLE user_subscriptions (
    subscription_id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL,
    podcast_id INTEGER NOT NULL,
    subscribed_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    notification_enabled BOOLEAN NOT NULL DEFAULT TRUE,
    created_date TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_date TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    CONSTRAINT fk_subscription_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    CONSTRAINT fk_subscription_podcast FOREIGN KEY (podcast_id) REFERENCES podcasts(podcast_id) ON DELETE CASCADE,
    CONSTRAINT uq_user_podcast_subscription UNIQUE (user_id, podcast_id)
);

-- Indexes for user_subscriptions
CREATE INDEX idx_user_subscriptions_user_id ON user_subscriptions(user_id);
CREATE INDEX idx_user_subscriptions_podcast_id ON user_subscriptions(podcast_id);
CREATE INDEX idx_user_subscriptions_subscribed_at ON user_subscriptions(subscribed_at DESC);

-- user_podcast_interactions table: Track likes/dislikes/dismissals
CREATE TABLE user_podcast_interactions (
    interaction_id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL,
    podcast_id INTEGER NOT NULL,
    interaction_type VARCHAR(20) NOT NULL CHECK (interaction_type IN ('like', 'dislike', 'dismiss')),
    created_date TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    CONSTRAINT fk_interaction_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    CONSTRAINT fk_interaction_podcast FOREIGN KEY (podcast_id) REFERENCES podcasts(podcast_id) ON DELETE CASCADE,
    CONSTRAINT uq_user_podcast_interaction UNIQUE (user_id, podcast_id)
);

-- Indexes for user_podcast_interactions
CREATE INDEX idx_user_podcast_interactions_user_id ON user_podcast_interactions(user_id);
CREATE INDEX idx_user_podcast_interactions_podcast_id ON user_podcast_interactions(podcast_id);
CREATE INDEX idx_user_podcast_interactions_type ON user_podcast_interactions(interaction_type);

-- Update table count header in db_datamodel.md: 42 → 45 tables
```

#### Migration SQL (downgrade)
```sql
-- Drop tables in reverse order (foreign keys first)
DROP TABLE IF EXISTS user_podcast_interactions CASCADE;
DROP TABLE IF EXISTS user_subscriptions CASCADE;
DROP TABLE IF EXISTS listening_events CASCADE;
```

#### Migration Testing Checklist
- [ ] Migration created in correct directory
- [ ] `upgrade()` function complete and tested
- [ ] `downgrade()` function complete and tested
- [ ] Migration tested: `alembic upgrade head` (no errors)
- [ ] Rollback tested: `alembic downgrade -1` (successful)
- [ ] Database state verified after migration
- [ ] All foreign key constraints work correctly
- [ ] All indexes created successfully

---

### 2.2 Schema Documentation

#### Table 1: `listening_events`

**Action**: [x] New Table  [ ] Modified Existing

**Purpose**: Track user listening behavior for recommendation algorithm training.

**Schema Definition**:
```sql
CREATE TABLE listening_events (
    listening_event_id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL,
    podcast_id INTEGER NOT NULL,
    episode_id INTEGER NOT NULL,
    listen_date TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    duration_seconds INTEGER NOT NULL CHECK (duration_seconds >= 0),
    completion_rate NUMERIC(5,2) CHECK (completion_rate >= 0 AND completion_rate <= 100),
    device_type VARCHAR(50),
    created_date TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);
```

**Fields**:
| Field Name | Type | Nullable | Default | Description |
|------------|------|----------|---------|-------------|
| listening_event_id | SERIAL | NO | AUTO | Primary key |
| user_id | INTEGER | NO | - | Foreign key to users table |
| podcast_id | INTEGER | NO | - | Foreign key to podcasts table |
| episode_id | INTEGER | NO | - | Foreign key to episodes table |
| listen_date | TIMESTAMP WITH TIME ZONE | NO | NOW() | When user listened to episode |
| duration_seconds | INTEGER | NO | - | How many seconds user listened (0-episode duration) |
| completion_rate | NUMERIC(5,2) | YES | NULL | Percentage completed (0.00-100.00) |
| device_type | VARCHAR(50) | YES | NULL | Device: web/mobile/tablet/unknown |
| created_date | TIMESTAMP WITH TIME ZONE | NO | NOW() | Record creation timestamp |

**Indexes**:
| Index Name | Fields | Type | Purpose |
|------------|--------|------|---------|
| idx_listening_events_user_id | user_id | BTREE | Fast user listening history queries |
| idx_listening_events_podcast_id | podcast_id | BTREE | Fast podcast popularity queries |
| idx_listening_events_episode_id | episode_id | BTREE | Fast episode listening stats |
| idx_listening_events_listen_date | listen_date DESC | BTREE | Time-series queries (recent listens) |
| idx_listening_events_user_listen_date | user_id, listen_date DESC | BTREE | User history sorted by date |

**Foreign Keys**:
| Column | References | On Delete | On Update |
|--------|------------|-----------|-----------|
| user_id | users(user_id) | CASCADE | CASCADE |
| podcast_id | podcasts(podcast_id) | CASCADE | CASCADE |
| episode_id | episodes(episode_id) | CASCADE | CASCADE |

**Constraints**:
| Constraint Name | Type | Definition |
|----------------|------|------------|
| chk_duration_positive | CHECK | duration_seconds >= 0 |
| chk_completion_rate | CHECK | completion_rate >= 0 AND completion_rate <= 100 |

**Notes**:
- `completion_rate` calculated as: (duration_seconds / episode_duration_seconds) * 100
- `device_type` values: 'web', 'ios', 'android', 'tablet', 'unknown'
- Multiple listening events can exist for same user+episode (re-listens tracked)
- Used for collaborative filtering (find users with similar listening patterns)

---

#### Table 2: `user_subscriptions`

**Action**: [x] New Table  [ ] Modified Existing

**Purpose**: Track which podcasts users subscribe to for notifications and recommendations.

**Schema Definition**:
```sql
CREATE TABLE user_subscriptions (
    subscription_id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL,
    podcast_id INTEGER NOT NULL,
    subscribed_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    notification_enabled BOOLEAN NOT NULL DEFAULT TRUE,
    created_date TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_date TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_user_podcast_subscription UNIQUE (user_id, podcast_id)
);
```

**Fields**:
| Field Name | Type | Nullable | Default | Description |
|------------|------|----------|---------|-------------|
| subscription_id | SERIAL | NO | AUTO | Primary key |
| user_id | INTEGER | NO | - | Foreign key to users table |
| podcast_id | INTEGER | NO | - | Foreign key to podcasts table |
| subscribed_at | TIMESTAMP WITH TIME ZONE | NO | NOW() | When user subscribed |
| notification_enabled | BOOLEAN | NO | TRUE | Whether to send episode notifications |
| created_date | TIMESTAMP WITH TIME ZONE | NO | NOW() | Record creation timestamp |
| updated_date | TIMESTAMP WITH TIME ZONE | NO | NOW() | Last update timestamp |

**Indexes**:
| Index Name | Fields | Type | Purpose |
|------------|--------|------|---------|
| idx_user_subscriptions_user_id | user_id | BTREE | Fast user subscription list queries |
| idx_user_subscriptions_podcast_id | podcast_id | BTREE | Fast podcast subscriber count queries |
| idx_user_subscriptions_subscribed_at | subscribed_at DESC | BTREE | Recent subscriptions for trending |

**Foreign Keys**:
| Column | References | On Delete | On Update |
|--------|------------|-----------|-----------|
| user_id | users(user_id) | CASCADE | CASCADE |
| podcast_id | podcasts(podcast_id) | CASCADE | CASCADE |

**Constraints**:
| Constraint Name | Type | Definition |
|----------------|------|------------|
| uq_user_podcast_subscription | UNIQUE | (user_id, podcast_id) |

**Notes**:
- Unique constraint prevents duplicate subscriptions
- `notification_enabled` can be toggled without unsubscribing
- Subscription count used as signal for recommendation popularity
- `updated_date` auto-updated on notification_enabled toggle

---

#### Table 3: `user_podcast_interactions`

**Action**: [x] New Table  [ ] Modified Existing

**Purpose**: Track explicit user feedback on podcasts (likes, dislikes, dismissals).

**Schema Definition**:
```sql
CREATE TABLE user_podcast_interactions (
    interaction_id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL,
    podcast_id INTEGER NOT NULL,
    interaction_type VARCHAR(20) NOT NULL CHECK (interaction_type IN ('like', 'dislike', 'dismiss')),
    created_date TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_user_podcast_interaction UNIQUE (user_id, podcast_id)
);
```

**Fields**:
| Field Name | Type | Nullable | Default | Description |
|------------|------|----------|---------|-------------|
| interaction_id | SERIAL | NO | AUTO | Primary key |
| user_id | INTEGER | NO | - | Foreign key to users table |
| podcast_id | INTEGER | NO | - | Foreign key to podcasts table |
| interaction_type | VARCHAR(20) | NO | - | Type: 'like', 'dislike', or 'dismiss' |
| created_date | TIMESTAMP WITH TIME ZONE | NO | NOW() | When interaction occurred |

**Indexes**:
| Index Name | Fields | Type | Purpose |
|------------|--------|------|---------|
| idx_user_podcast_interactions_user_id | user_id | BTREE | Fast user interaction queries |
| idx_user_podcast_interactions_podcast_id | podcast_id | BTREE | Fast podcast engagement stats |
| idx_user_podcast_interactions_type | interaction_type | BTREE | Filter by interaction type |

**Foreign Keys**:
| Column | References | On Delete | On Update |
|--------|------------|-----------|-----------|
| user_id | users(user_id) | CASCADE | CASCADE |
| podcast_id | podcasts(podcast_id) | CASCADE | CASCADE |

**Constraints**:
| Constraint Name | Type | Definition |
|----------------|------|------------|
| uq_user_podcast_interaction | UNIQUE | (user_id, podcast_id) |
| chk_interaction_type | CHECK | interaction_type IN ('like', 'dislike', 'dismiss') |

**Notes**:
- Unique constraint: Users can only have one interaction per podcast
- If user changes interaction (like → dislike), row is UPDATED not duplicated
- `dismiss` = "Don't show me this podcast in recommendations"
- Used for explicit feedback in recommendation scoring

---

### 2.3 docs/db_datamodel.md Update

**Sections to Update**:
- [x] Table count in header (42 → 45 tables)
- [x] New table section: Listening & Subscriptions Tables
- [x] Indexes section (15 new indexes)
- [x] Foreign keys section (9 new foreign keys)
- [x] Referenced By section (podcasts, episodes, users tables)

**Documentation Snippet** (copy this into db_datamodel.md):
```markdown
### Listening & Subscriptions Tables

#### Table: `listening_events`
- **Type**: Table
- **Description**: Tracks user listening behavior for recommendation algorithm training

**Fields**:
| Field | Type | Nullable | Default | Description |
|-------|------|----------|---------|-------------|
| listening_event_id | SERIAL (PK) | NO | auto | Primary key |
| user_id | INTEGER (FK) | NO | - | User who listened |
| podcast_id | INTEGER (FK) | NO | - | Podcast listened to |
| episode_id | INTEGER (FK) | NO | - | Episode listened to |
| listen_date | TIMESTAMP WITH TIME ZONE | NO | now() | When listening occurred |
| duration_seconds | INTEGER | NO | - | Seconds listened (0 to episode duration) |
| completion_rate | NUMERIC(5,2) | YES | NULL | Percentage completed (0.00-100.00) |
| device_type | VARCHAR(50) | YES | NULL | Device: web/ios/android/tablet/unknown |
| created_date | TIMESTAMP WITH TIME ZONE | NO | now() | Record creation timestamp |

**Indexes**:
- PRIMARY KEY: `pk_listening_events` on (listening_event_id)
- INDEX: `idx_listening_events_user_id` on (user_id)
- INDEX: `idx_listening_events_podcast_id` on (podcast_id)
- INDEX: `idx_listening_events_episode_id` on (episode_id)
- INDEX: `idx_listening_events_listen_date` on (listen_date DESC)
- INDEX: `idx_listening_events_user_listen_date` on (user_id, listen_date DESC)

**Constraints**:
- CHECK: `chk_duration_positive` - duration_seconds >= 0
- CHECK: `chk_completion_rate` - completion_rate >= 0 AND completion_rate <= 100

**Foreign Keys**:
- user_id → users(user_id) ON DELETE CASCADE
- podcast_id → podcasts(podcast_id) ON DELETE CASCADE
- episode_id → episodes(episode_id) ON DELETE CASCADE

---

#### Table: `user_subscriptions`
- **Type**: Table
- **Description**: Tracks which podcasts users subscribe to for notifications and recommendations

**Fields**:
| Field | Type | Nullable | Default | Description |
|-------|------|----------|---------|-------------|
| subscription_id | SERIAL (PK) | NO | auto | Primary key |
| user_id | INTEGER (FK) | NO | - | Subscriber user ID |
| podcast_id | INTEGER (FK) | NO | - | Subscribed podcast ID |
| subscribed_at | TIMESTAMP WITH TIME ZONE | NO | now() | Subscription timestamp |
| notification_enabled | BOOLEAN | NO | true | Send episode notifications |
| created_date | TIMESTAMP WITH TIME ZONE | NO | now() | Record creation timestamp |
| updated_date | TIMESTAMP WITH TIME ZONE | NO | now() | Last update timestamp |

**Indexes**:
- PRIMARY KEY: `pk_user_subscriptions` on (subscription_id)
- UNIQUE: `uq_user_podcast_subscription` on (user_id, podcast_id)
- INDEX: `idx_user_subscriptions_user_id` on (user_id)
- INDEX: `idx_user_subscriptions_podcast_id` on (podcast_id)
- INDEX: `idx_user_subscriptions_subscribed_at` on (subscribed_at DESC)

**Foreign Keys**:
- user_id → users(user_id) ON DELETE CASCADE
- podcast_id → podcasts(podcast_id) ON DELETE CASCADE

---

#### Table: `user_podcast_interactions`
- **Type**: Table
- **Description**: Tracks explicit user feedback on podcasts (likes, dislikes, dismissals)

**Fields**:
| Field | Type | Nullable | Default | Description |
|-------|------|----------|---------|-------------|
| interaction_id | SERIAL (PK) | NO | auto | Primary key |
| user_id | INTEGER (FK) | NO | - | User who interacted |
| podcast_id | INTEGER (FK) | NO | - | Podcast interacted with |
| interaction_type | VARCHAR(20) | NO | - | Type: like/dislike/dismiss |
| created_date | TIMESTAMP WITH TIME ZONE | NO | now() | Interaction timestamp |

**Indexes**:
- PRIMARY KEY: `pk_user_podcast_interactions` on (interaction_id)
- UNIQUE: `uq_user_podcast_interaction` on (user_id, podcast_id)
- INDEX: `idx_user_podcast_interactions_user_id` on (user_id)
- INDEX: `idx_user_podcast_interactions_podcast_id` on (podcast_id)
- INDEX: `idx_user_podcast_interactions_type` on (interaction_type)

**Constraints**:
- CHECK: `chk_interaction_type` - interaction_type IN ('like', 'dislike', 'dismiss')

**Foreign Keys**:
- user_id → users(user_id) ON DELETE CASCADE
- podcast_id → podcasts(podcast_id) ON DELETE CASCADE
```

---

### 2.4 Test Database Update

#### conftest.py Changes
- [x] Test fixtures updated to include new tables
- [x] Test data factories created for all 3 tables
- [x] Database session fixtures compatible with new schema

**Test Fixtures to Add** (`backend/tests/conftest.py`):
```python
@pytest.fixture
async def listening_event(test_db, user, podcast, episode):
    """Create test listening event"""
    event = ListeningEvent(
        user_id=user.user_id,
        podcast_id=podcast.podcast_id,
        episode_id=episode.episode_id,
        duration_seconds=300,
        completion_rate=50.0,
        device_type="web"
    )
    test_db.add(event)
    await test_db.commit()
    return event

@pytest.fixture
async def subscription(test_db, user, podcast):
    """Create test subscription"""
    sub = UserSubscription(
        user_id=user.user_id,
        podcast_id=podcast.podcast_id,
        notification_enabled=True
    )
    test_db.add(sub)
    await test_db.commit()
    return sub

@pytest.fixture
async def interaction(test_db, user, podcast):
    """Create test interaction"""
    inter = UserPodcastInteraction(
        user_id=user.user_id,
        podcast_id=podcast.podcast_id,
        interaction_type="like"
    )
    test_db.add(inter)
    await test_db.commit()
    return inter
```

#### Test Database Schema Validation
- [ ] Tests run successfully against new schema
- [ ] Test data creation works with new fields
- [ ] Foreign key constraints work in tests
- [ ] Unique constraints properly validated

---

## 3. API Changes

### API Changes Required
- [x] **YES** - API endpoints will be added (5 new endpoints)
- [ ] **NO** - No API changes

---

### 3.1 Endpoints Added/Modified

#### Endpoint 1: Track Listening Event

| Attribute | Value |
|-----------|-------|
| **Method** | POST |
| **Backend URL** | `/api/v1/listening-events` |
| **Frontend URL** | `/api/v1/listening-events` |
| **Authentication** | Required (JWT) |
| **Authorization** | Any Authenticated User |

**Request Schema**:
```json
{
  "podcast_id": 123,
  "episode_id": 456,
  "duration_seconds": 300,
  "completion_rate": 50.0,
  "device_type": "web"
}
```

**Response Schema (Success - 201 Created)**:
```json
{
  "listening_event_id": 789,
  "user_id": 1,
  "podcast_id": 123,
  "episode_id": 456,
  "listen_date": "2025-11-09T14:30:00Z",
  "duration_seconds": 300,
  "completion_rate": 50.0,
  "device_type": "web"
}
```

**Response Schema (Error - 400 Bad Request)**:
```json
{
  "detail": "duration_seconds must be between 0 and episode duration (600)"
}
```

**Status Codes**:
- `201 Created` - Listening event tracked successfully
- `400 Bad Request` - Invalid data (duration > episode duration, completion_rate > 100)
- `401 Unauthorized` - Not authenticated
- `404 Not Found` - Podcast or episode not found

**Business Logic**:
1. Validate user is authenticated
2. Verify podcast and episode exist
3. Validate duration_seconds ≤ episode audio_duration_seconds
4. Validate completion_rate is 0-100 (if provided)
5. If completion_rate not provided, calculate: (duration_seconds / episode_duration) * 100
6. Create listening_event record
7. Return created event

**Usage**: Called by audio player when user finishes listening or pauses for >30 seconds.

---

#### Endpoint 2: Get User Listening History

| Attribute | Value |
|-----------|-------|
| **Method** | GET |
| **Backend URL** | `/api/v1/users/me/listening-history` |
| **Frontend URL** | `/api/v1/users/me/listening-history` |
| **Authentication** | Required (JWT) |
| **Authorization** | Any Authenticated User (self-only) |

**Query Parameters**:
- `limit` (int, optional, default=20): Results per page (1-100)
- `offset` (int, optional, default=0): Pagination offset
- `podcast_id` (int, optional): Filter by specific podcast
- `date_from` (date, optional): Filter from date (YYYY-MM-DD)
- `date_to` (date, optional): Filter to date (YYYY-MM-DD)

**Response Schema (Success - 200 OK)**:
```json
{
  "items": [
    {
      "listening_event_id": 789,
      "podcast_id": 123,
      "podcast_title": "Tech News Daily",
      "episode_id": 456,
      "episode_title": "Episode 45: AI Breakthrough",
      "listen_date": "2025-11-09T14:30:00Z",
      "duration_seconds": 300,
      "completion_rate": 50.0,
      "device_type": "web"
    }
  ],
  "total": 150,
  "limit": 20,
  "offset": 0
}
```

**Status Codes**:
- `200 OK` - Listening history retrieved
- `401 Unauthorized` - Not authenticated
- `400 Bad Request` - Invalid query parameters

**Business Logic**:
1. Get authenticated user ID from JWT
2. Query listening_events filtered by user_id
3. Join with podcasts and episodes for titles
4. Apply optional filters (podcast_id, date range)
5. Order by listen_date DESC
6. Paginate results
7. Return listening history with podcast/episode metadata

---

#### Endpoint 3: Subscribe to Podcast

| Attribute | Value |
|-----------|-------|
| **Method** | POST |
| **Backend URL** | `/api/v1/subscriptions` |
| **Frontend URL** | `/api/v1/subscriptions` |
| **Authentication** | Required (JWT) |
| **Authorization** | Any Authenticated User |

**Request Schema**:
```json
{
  "podcast_id": 123,
  "notification_enabled": true
}
```

**Response Schema (Success - 201 Created)**:
```json
{
  "subscription_id": 456,
  "user_id": 1,
  "podcast_id": 123,
  "subscribed_at": "2025-11-09T14:30:00Z",
  "notification_enabled": true
}
```

**Response Schema (Error - 409 Conflict)**:
```json
{
  "detail": "Already subscribed to this podcast"
}
```

**Status Codes**:
- `201 Created` - Subscription created
- `400 Bad Request` - Invalid podcast_id
- `401 Unauthorized` - Not authenticated
- `404 Not Found` - Podcast not found
- `409 Conflict` - Already subscribed (unique constraint violation)

**Business Logic**:
1. Validate user authenticated
2. Verify podcast exists
3. Check for existing subscription (upsert behavior)
4. If exists: return 409 Conflict
5. If not exists: create subscription
6. Return created subscription

---

#### Endpoint 4: Unsubscribe from Podcast

| Attribute | Value |
|-----------|-------|
| **Method** | DELETE |
| **Backend URL** | `/api/v1/subscriptions/{podcast_id}` |
| **Frontend URL** | `/api/v1/subscriptions/{podcast_id}` |
| **Authentication** | Required (JWT) |
| **Authorization** | Any Authenticated User (self-only) |

**Response Schema (Success - 204 No Content)**:
```
(Empty body)
```

**Response Schema (Error - 404 Not Found)**:
```json
{
  "detail": "Subscription not found"
}
```

**Status Codes**:
- `204 No Content` - Subscription deleted successfully
- `401 Unauthorized` - Not authenticated
- `404 Not Found` - Subscription not found for this user

**Business Logic**:
1. Get authenticated user ID from JWT
2. Delete subscription WHERE user_id = ? AND podcast_id = ?
3. If no rows affected: return 404
4. If deleted: return 204

---

#### Endpoint 5: List User Subscriptions

| Attribute | Value |
|-----------|-------|
| **Method** | GET |
| **Backend URL** | `/api/v1/users/me/subscriptions` |
| **Frontend URL** | `/api/v1/users/me/subscriptions` |
| **Authentication** | Required (JWT) |
| **Authorization** | Any Authenticated User (self-only) |

**Query Parameters**:
- `limit` (int, optional, default=50): Results per page (1-100)
- `offset` (int, optional, default=0): Pagination offset

**Response Schema (Success - 200 OK)**:
```json
{
  "items": [
    {
      "subscription_id": 456,
      "podcast_id": 123,
      "podcast_title": "Tech News Daily",
      "podcast_description": "Daily tech news",
      "subscribed_at": "2025-11-09T14:30:00Z",
      "notification_enabled": true,
      "episode_count": 45
    }
  ],
  "total": 12,
  "limit": 50,
  "offset": 0
}
```

**Status Codes**:
- `200 OK` - Subscriptions retrieved
- `401 Unauthorized` - Not authenticated

**Business Logic**:
1. Get authenticated user ID from JWT
2. Query user_subscriptions filtered by user_id
3. Join with podcasts table for metadata
4. Order by subscribed_at DESC
5. Paginate results
6. Return subscriptions with podcast details

---

### 3.2 Frontend/Backend URL Alignment Verification

**Verification Checklist**:
- [x] Backend URL matches frontend URL exactly
- [x] Path parameters consistent (podcast_id used in delete)
- [x] Query parameters documented
- [x] Request/response schemas match on both sides

**URL Comparison Table**:
| Backend URL | Frontend URL | Match? |
|-------------|--------------|--------|
| POST /api/v1/listening-events | POST /api/v1/listening-events | ✅ |
| GET /api/v1/users/me/listening-history | GET /api/v1/users/me/listening-history | ✅ |
| POST /api/v1/subscriptions | POST /api/v1/subscriptions | ✅ |
| DELETE /api/v1/subscriptions/{podcast_id} | DELETE /api/v1/subscriptions/{podcast_id} | ✅ |
| GET /api/v1/users/me/subscriptions | GET /api/v1/users/me/subscriptions | ✅ |

---

### 3.3 docs/api-design.md Update

**Sections to Update**:
- [x] Endpoint list (add 5 new endpoints to table)
- [x] New section: "Listening History & Subscriptions"
- [x] Request/response examples for all 5 endpoints
- [x] Error response documentation
- [x] Authentication/authorization requirements

**Documentation Snippet** (copy this into api-design.md):

```markdown
## Listening History & Subscriptions

### Track Listening Event

**POST** `/api/v1/listening-events`

Track when a user listens to an episode (called by audio player).

**Authentication**: Required (JWT)

**Request Body**:
```json
{
  "podcast_id": 123,
  "episode_id": 456,
  "duration_seconds": 300,
  "completion_rate": 50.0,
  "device_type": "web"
}
```

**Response (201 Created)**:
```json
{
  "listening_event_id": 789,
  "user_id": 1,
  "podcast_id": 123,
  "episode_id": 456,
  "listen_date": "2025-11-09T14:30:00Z",
  "duration_seconds": 300,
  "completion_rate": 50.0,
  "device_type": "web"
}
```

**Errors**:
- 400: Invalid data (duration > episode duration)
- 401: Not authenticated
- 404: Podcast or episode not found

---

### Get Listening History

**GET** `/api/v1/users/me/listening-history`

Retrieve user's listening history with pagination.

**Authentication**: Required (JWT)

**Query Parameters**:
- `limit` (int, optional, default=20): Results per page
- `offset` (int, optional, default=0): Pagination offset
- `podcast_id` (int, optional): Filter by podcast
- `date_from` (date, optional): Filter from date
- `date_to` (date, optional): Filter to date

**Response (200 OK)**:
```json
{
  "items": [
    {
      "listening_event_id": 789,
      "podcast_title": "Tech News Daily",
      "episode_title": "Episode 45",
      "listen_date": "2025-11-09T14:30:00Z",
      "duration_seconds": 300,
      "completion_rate": 50.0
    }
  ],
  "total": 150,
  "limit": 20,
  "offset": 0
}
```

---

### Subscribe to Podcast

**POST** `/api/v1/subscriptions`

Subscribe to a podcast for recommendations and notifications.

**Authentication**: Required (JWT)

**Request Body**:
```json
{
  "podcast_id": 123,
  "notification_enabled": true
}
```

**Response (201 Created)**:
```json
{
  "subscription_id": 456,
  "podcast_id": 123,
  "subscribed_at": "2025-11-09T14:30:00Z",
  "notification_enabled": true
}
```

**Errors**:
- 404: Podcast not found
- 409: Already subscribed

---

### Unsubscribe from Podcast

**DELETE** `/api/v1/subscriptions/{podcast_id}`

Unsubscribe from a podcast.

**Authentication**: Required (JWT)

**Response (204 No Content)**: Empty body

**Errors**:
- 404: Subscription not found

---

### List User Subscriptions

**GET** `/api/v1/users/me/subscriptions`

List all podcasts user is subscribed to.

**Authentication**: Required (JWT)

**Query Parameters**:
- `limit` (int, optional, default=50)
- `offset` (int, optional, default=0)

**Response (200 OK)**:
```json
{
  "items": [
    {
      "subscription_id": 456,
      "podcast_id": 123,
      "podcast_title": "Tech News Daily",
      "subscribed_at": "2025-11-09T14:30:00Z",
      "notification_enabled": true
    }
  ],
  "total": 12
}
```
```

---

## 4. Seed Data / Configuration

### Seed Data Required
- [ ] **YES** - Seed data or configuration needed
- [x] **NO** - No seed data required

**Justification**: Listening history and subscriptions are user-generated data. No seed data needed.

---

## 5. Test Requirements

### Test Coverage Target
- **Minimum Coverage**: 85%
- **Target Coverage**: 90%+

---

### 5.1 Unit Tests

**Test File**: `backend/tests/unit/services/test_listening_history_service.py`

**Test Cases Required** (20+ tests):

#### Listening Event Tracking Tests
```python
def test_track_listening_event_valid_data():
    """Test tracking valid listening event"""
    # Arrange
    data = {
        "podcast_id": 1,
        "episode_id": 1,
        "duration_seconds": 300,
        "completion_rate": 50.0,
        "device_type": "web"
    }

    # Act
    event = await service.track_listening_event(user_id=1, data=data)

    # Assert
    assert event.user_id == 1
    assert event.duration_seconds == 300
    assert event.completion_rate == 50.0
```

**Additional Test Cases**:
- [x] `test_track_listening_event_valid_data`
- [x] `test_track_listening_event_calculates_completion_rate`
- [x] `test_track_listening_event_duration_exceeds_episode_duration_fails`
- [x] `test_track_listening_event_negative_duration_fails`
- [x] `test_track_listening_event_completion_rate_over_100_fails`
- [x] `test_track_listening_event_nonexistent_podcast_fails`
- [x] `test_track_listening_event_nonexistent_episode_fails`
- [x] `test_get_listening_history_paginated`
- [x] `test_get_listening_history_filtered_by_podcast`
- [x] `test_get_listening_history_filtered_by_date_range`
- [x] `test_get_listening_history_empty_for_new_user`

#### Subscription Tests
- [x] `test_subscribe_to_podcast_creates_subscription`
- [x] `test_subscribe_to_podcast_already_subscribed_fails`
- [x] `test_subscribe_to_nonexistent_podcast_fails`
- [x] `test_unsubscribe_from_podcast_deletes_subscription`
- [x] `test_unsubscribe_from_nonexistent_subscription_fails`
- [x] `test_list_subscriptions_returns_all_user_subscriptions`
- [x] `test_list_subscriptions_empty_for_new_user`
- [x] `test_update_notification_preference`

#### Interaction Tests
- [x] `test_record_like_interaction`
- [x] `test_record_dislike_interaction`
- [x] `test_record_dismiss_interaction`
- [x] `test_update_existing_interaction`

---

### 5.2 Integration Tests

**Test File**: `backend/tests/integration/test_listening_history_api.py`

**Test Cases Required** (15+ tests):

#### API Endpoint Tests
- [x] `test_post_listening_event_endpoint_success`
- [x] `test_post_listening_event_endpoint_unauthorized`
- [x] `test_post_listening_event_endpoint_invalid_data`
- [x] `test_get_listening_history_endpoint_success`
- [x] `test_get_listening_history_endpoint_pagination`
- [x] `test_post_subscription_endpoint_success`
- [x] `test_post_subscription_endpoint_duplicate_fails`
- [x] `test_delete_subscription_endpoint_success`
- [x] `test_delete_subscription_endpoint_not_found`
- [x] `test_get_subscriptions_endpoint_success`
- [x] `test_listening_event_persists_to_database`
- [x] `test_subscription_persists_to_database`
- [x] `test_foreign_key_constraints_enforced`
- [x] `test_unique_constraints_enforced`
- [x] `test_cascade_delete_on_user_deletion`

---

### 5.3 Frontend Tests (Minimal for Part 1)

**Test File**: `frontend/tests/api/listening-history.test.ts`

**Test Cases Required** (5 tests):

#### API Client Tests
- [x] `test_track_listening_event_api_client`
- [x] `test_get_listening_history_api_client`
- [x] `test_subscribe_api_client`
- [x] `test_unsubscribe_api_client`
- [x] `test_get_subscriptions_api_client`

**Note**: Full frontend UI tests in Part 3.

---

## 6. Security Considerations

### Security Requirements
- [x] **Authentication Required**: Yes (all endpoints)
- [x] **Authorization Required**: User can only access own data
- [x] **Input Validation**: All fields validated
- [x] **Output Sanitization**: Not applicable (no HTML rendering)

---

### 6.1 Input Validation

**Fields to Validate**:
| Field | Validation Rules |
|-------|------------------|
| podcast_id | Integer, must exist in database |
| episode_id | Integer, must exist in database |
| duration_seconds | Integer ≥ 0, ≤ episode duration |
| completion_rate | Decimal 0.00-100.00 |
| device_type | Enum: web/ios/android/tablet/unknown |
| notification_enabled | Boolean |

**Validation Implementation**:
```python
from pydantic import BaseModel, Field, validator

class ListeningEventCreate(BaseModel):
    podcast_id: int = Field(..., gt=0)
    episode_id: int = Field(..., gt=0)
    duration_seconds: int = Field(..., ge=0)
    completion_rate: Optional[float] = Field(None, ge=0.0, le=100.0)
    device_type: Optional[str] = Field(None, max_length=50)

    @validator('device_type')
    def validate_device_type(cls, v):
        if v and v not in ['web', 'ios', 'android', 'tablet', 'unknown']:
            raise ValueError("Invalid device_type")
        return v
```

---

### 6.2 Security Checklist

- [x] **SQL Injection Prevention**: All queries use SQLAlchemy ORM with parameterized statements
- [ ] **XSS Prevention**: Not applicable (no HTML rendering)
- [ ] **CSRF Prevention**: Not applicable (JWT-based auth)
- [x] **Authentication**: JWT tokens validated on all endpoints
- [x] **Authorization**: User ID extracted from JWT, can only access own data
- [ ] **Secrets Management**: No API keys needed
- [x] **Rate Limiting**: Inherited from F022 (Rate Limiting feature)
- [x] **HTTPS Only**: All API calls over HTTPS in production

**Authorization Pattern**:
```python
from fastapi import Depends
from app.core.auth import get_current_user

@router.post("/listening-events")
async def track_listening_event(
    data: ListeningEventCreate,
    current_user: User = Depends(get_current_user)
):
    # current_user.user_id automatically enforces user can only track own events
    event = await service.track_listening_event(
        user_id=current_user.user_id,
        data=data
    )
    return event
```

---

### 6.3 Security Scanning

**Tools to Run**:
- [x] `bandit -r backend/app/services/listening_history_service.py`
- [x] `bandit -r backend/app/api/v1/listening_history.py`
- [ ] `npm audit` - Not applicable (no frontend dependencies)
- [x] Manual review of authorization logic

**Expected Result**: No HIGH or CRITICAL severity issues

---

## 7. Performance Requirements

### Performance Targets

| Metric | Target | Measurement Method |
|--------|--------|-------------------|
| POST /listening-events (p95) | < 100ms | API monitoring |
| GET /listening-history (p95) | < 200ms | API monitoring |
| GET /subscriptions (p95) | < 150ms | API monitoring |
| Database query time | < 50ms | Query EXPLAIN |
| Listening event write throughput | 1000+/min | Load testing |

---

### 7.1 Database Performance

**Query Optimization**:
- [x] No N+1 queries (use joins for listening history + podcast/episode data)
- [x] Appropriate indexes defined on all foreign keys
- [x] Composite index on (user_id, listen_date) for fast user history queries
- [x] Pagination implemented for large result sets

**Example Optimized Query**:
```sql
-- GOOD: Single query with joins
SELECT
    le.listening_event_id,
    le.listen_date,
    le.duration_seconds,
    le.completion_rate,
    p.title as podcast_title,
    e.title as episode_title
FROM listening_events le
JOIN podcasts p ON p.podcast_id = le.podcast_id
JOIN episodes e ON e.episode_id = le.episode_id
WHERE le.user_id = $1
ORDER BY le.listen_date DESC
LIMIT 20 OFFSET 0;

-- Execution time: ~15ms (with indexes)
```

**Query EXPLAIN Analysis**:
```sql
EXPLAIN ANALYZE
SELECT * FROM listening_events
WHERE user_id = 1
ORDER BY listen_date DESC
LIMIT 20;

-- Expected: Index Scan using idx_listening_events_user_listen_date
-- Cost: 0.42..8.44 rows=20
```

---

### 7.2 Caching Strategy

**Caching Needed**: [ ] Yes [x] No

**Justification**:
- Listening events are write-heavy (tracking as users listen)
- History queries return recent user data (not frequently cached)
- Subscriptions change frequently (subscribe/unsubscribe)
- Caching would add complexity without significant benefit
- Part 2 (Recommendation Engine) will cache recommendation results

**Future Consideration**: If GET /listening-history becomes slow, cache recent history (last 50 events) in Redis with 5-minute TTL.

---

## 8. Implementation Details

### 8.1 Backend Implementation

**Files to Create**:
- `backend/app/models/listening_event.py` - ListeningEvent model
- `backend/app/models/user_subscription.py` - UserSubscription model
- `backend/app/models/user_podcast_interaction.py` - UserPodcastInteraction model
- `backend/app/schemas/listening_history.py` - Pydantic schemas
- `backend/app/services/listening_history_service.py` - Business logic
- `backend/app/services/subscription_service.py` - Subscription logic
- `backend/app/api/v1/listening_history.py` - API endpoints

**Key Classes**:

#### ListeningEvent Model
```python
from sqlalchemy import Column, Integer, String, Numeric, ForeignKey, TIMESTAMP, CheckConstraint
from sqlalchemy.sql import func
from app.core.database import Base

class ListeningEvent(Base):
    __tablename__ = "listening_events"

    listening_event_id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False)
    podcast_id = Column(Integer, ForeignKey("podcasts.podcast_id", ondelete="CASCADE"), nullable=False)
    episode_id = Column(Integer, ForeignKey("episodes.episode_id", ondelete="CASCADE"), nullable=False)
    listen_date = Column(TIMESTAMP(timezone=True), server_default=func.now(), nullable=False)
    duration_seconds = Column(Integer, nullable=False)
    completion_rate = Column(Numeric(5, 2), nullable=True)
    device_type = Column(String(50), nullable=True)
    created_date = Column(TIMESTAMP(timezone=True), server_default=func.now(), nullable=False)

    __table_args__ = (
        CheckConstraint('duration_seconds >= 0', name='chk_duration_positive'),
        CheckConstraint('completion_rate >= 0 AND completion_rate <= 100', name='chk_completion_rate'),
    )
```

#### ListeningHistoryService
```python
class ListeningHistoryService:
    """Service for tracking and retrieving listening history"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def track_listening_event(
        self,
        user_id: int,
        data: ListeningEventCreate
    ) -> ListeningEvent:
        """
        Track a listening event

        Args:
            user_id: User who listened
            data: Listening event data

        Returns:
            Created listening event

        Raises:
            ValueError: If duration exceeds episode duration
            NotFoundError: If podcast or episode not found
        """
        # Validate podcast and episode exist
        podcast = await self._get_podcast(data.podcast_id)
        episode = await self._get_episode(data.episode_id)

        # Validate duration
        if data.duration_seconds > episode.audio_duration_seconds:
            raise ValueError(
                f"duration_seconds ({data.duration_seconds}) exceeds "
                f"episode duration ({episode.audio_duration_seconds})"
            )

        # Calculate completion rate if not provided
        completion_rate = data.completion_rate
        if completion_rate is None:
            completion_rate = (data.duration_seconds / episode.audio_duration_seconds) * 100

        # Create listening event
        event = ListeningEvent(
            user_id=user_id,
            podcast_id=data.podcast_id,
            episode_id=data.episode_id,
            duration_seconds=data.duration_seconds,
            completion_rate=completion_rate,
            device_type=data.device_type
        )

        self.db.add(event)
        await self.db.commit()
        await self.db.refresh(event)

        return event

    async def get_listening_history(
        self,
        user_id: int,
        limit: int = 20,
        offset: int = 0,
        podcast_id: Optional[int] = None,
        date_from: Optional[date] = None,
        date_to: Optional[date] = None
    ) -> ListeningHistoryResponse:
        """
        Retrieve user's listening history with pagination and filters

        Args:
            user_id: User ID
            limit: Results per page
            offset: Pagination offset
            podcast_id: Filter by podcast (optional)
            date_from: Filter from date (optional)
            date_to: Filter to date (optional)

        Returns:
            Paginated listening history
        """
        # Build query
        query = (
            select(ListeningEvent, Podcast.title, Episode.title)
            .join(Podcast, ListeningEvent.podcast_id == Podcast.podcast_id)
            .join(Episode, ListeningEvent.episode_id == Episode.episode_id)
            .where(ListeningEvent.user_id == user_id)
        )

        # Apply filters
        if podcast_id:
            query = query.where(ListeningEvent.podcast_id == podcast_id)
        if date_from:
            query = query.where(ListeningEvent.listen_date >= date_from)
        if date_to:
            query = query.where(ListeningEvent.listen_date <= date_to)

        # Count total
        count_query = select(func.count()).select_from(query.subquery())
        total = await self.db.scalar(count_query)

        # Paginate
        query = query.order_by(ListeningEvent.listen_date.desc())
        query = query.limit(limit).offset(offset)

        # Execute
        result = await self.db.execute(query)
        rows = result.all()

        # Build response
        items = [
            {
                "listening_event_id": row[0].listening_event_id,
                "podcast_id": row[0].podcast_id,
                "podcast_title": row[1],
                "episode_id": row[0].episode_id,
                "episode_title": row[2],
                "listen_date": row[0].listen_date,
                "duration_seconds": row[0].duration_seconds,
                "completion_rate": row[0].completion_rate,
                "device_type": row[0].device_type
            }
            for row in rows
        ]

        return ListeningHistoryResponse(
            items=items,
            total=total,
            limit=limit,
            offset=offset
        )
```

#### SubscriptionService
```python
class SubscriptionService:
    """Service for managing podcast subscriptions"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def subscribe(
        self,
        user_id: int,
        podcast_id: int,
        notification_enabled: bool = True
    ) -> UserSubscription:
        """
        Subscribe user to podcast

        Args:
            user_id: User ID
            podcast_id: Podcast ID
            notification_enabled: Enable notifications

        Returns:
            Created subscription

        Raises:
            ConflictError: If already subscribed
            NotFoundError: If podcast not found
        """
        # Validate podcast exists
        podcast = await self._get_podcast(podcast_id)

        # Check for existing subscription
        existing = await self._get_subscription(user_id, podcast_id)
        if existing:
            raise ConflictError("Already subscribed to this podcast")

        # Create subscription
        subscription = UserSubscription(
            user_id=user_id,
            podcast_id=podcast_id,
            notification_enabled=notification_enabled
        )

        self.db.add(subscription)
        await self.db.commit()
        await self.db.refresh(subscription)

        return subscription

    async def unsubscribe(self, user_id: int, podcast_id: int) -> None:
        """
        Unsubscribe user from podcast

        Args:
            user_id: User ID
            podcast_id: Podcast ID

        Raises:
            NotFoundError: If subscription not found
        """
        subscription = await self._get_subscription(user_id, podcast_id)
        if not subscription:
            raise NotFoundError("Subscription not found")

        await self.db.delete(subscription)
        await self.db.commit()
```

---

### 8.2 Frontend Implementation (Minimal for Part 1)

**Files to Create**:
- `frontend/lib/api/listening-history.ts` - API client functions
- `frontend/types/listening-history.ts` - TypeScript types

**API Client Functions**:
```typescript
// frontend/lib/api/listening-history.ts
import { apiClient } from './client';
import type { ListeningEvent, ListeningHistoryResponse } from '@/types/listening-history';

export async function trackListeningEvent(data: {
  podcast_id: number;
  episode_id: number;
  duration_seconds: number;
  completion_rate?: number;
  device_type?: string;
}): Promise<ListeningEvent> {
  const response = await apiClient.post('/listening-events', data);
  return response.data;
}

export async function getListeningHistory(params?: {
  limit?: number;
  offset?: number;
  podcast_id?: number;
  date_from?: string;
  date_to?: string;
}): Promise<ListeningHistoryResponse> {
  const response = await apiClient.get('/users/me/listening-history', { params });
  return response.data;
}

export async function subscribe(podcast_id: number): Promise<void> {
  await apiClient.post('/subscriptions', { podcast_id, notification_enabled: true });
}

export async function unsubscribe(podcast_id: number): Promise<void> {
  await apiClient.delete(`/subscriptions/${podcast_id}`);
}
```

**Note**: Full frontend UI components in Part 3.

---

### 8.3 TDD Implementation Workflow

Follow strict **RED-GREEN-REFACTOR** cycle:

**Step 1: RED (Write Failing Test)**
```python
def test_track_listening_event():
    """Test tracking listening event"""
    data = ListeningEventCreate(
        podcast_id=1,
        episode_id=1,
        duration_seconds=300,
        device_type="web"
    )

    event = await service.track_listening_event(user_id=1, data=data)

    assert event.user_id == 1
    assert event.duration_seconds == 300
    # Test fails - function not implemented
```

**Step 2: GREEN (Minimal Code to Pass)**
```python
async def track_listening_event(user_id: int, data: ListeningEventCreate):
    event = ListeningEvent(
        user_id=user_id,
        podcast_id=data.podcast_id,
        episode_id=data.episode_id,
        duration_seconds=data.duration_seconds
    )
    db.add(event)
    await db.commit()
    return event
    # Test passes
```

**Step 3: REFACTOR (Add Validation, Error Handling)**
```python
async def track_listening_event(user_id: int, data: ListeningEventCreate):
    # Add validation
    podcast = await get_podcast(data.podcast_id)
    episode = await get_episode(data.episode_id)

    if data.duration_seconds > episode.audio_duration_seconds:
        raise ValueError("Duration exceeds episode duration")

    # Calculate completion rate
    completion_rate = (data.duration_seconds / episode.audio_duration_seconds) * 100

    # Create event
    event = ListeningEvent(...)
    # ... rest of implementation
    # Tests still pass
```

---

## 9. Rollback Plan

### Rollback Triggers
Rollback should be initiated if:
- [x] Deployment causes production errors
- [x] Database migration fails
- [x] Foreign key constraints cause cascading deletes
- [ ] Performance degrades significantly

---

### 9.1 Rollback Steps

**Step 1: Revert Code**
```bash
git revert <commit-sha>
git push origin claude/f041-podcast-recommendations-docs-011CUy1ib4fjQ9qv5M6e2Mqf
```

**Step 2: Rollback Database Migration**
```bash
# Rollback one migration
alembic downgrade -1

# Verify rollback successful
alembic current

# Verify tables dropped
psql -d podforger -c "\dt listening_events"
# Should return: Did not find any relation named "listening_events"
```

**Step 3: Clear Cache (if applicable)**
```bash
# Not applicable for Part 1 (no caching implemented)
```

**Step 4: Verify Application**
```bash
# Check application health
curl http://localhost:8000/health

# Run smoke tests
pytest tests/smoke/test_api_health.py
```

---

### 9.2 Rollback Testing

- [x] Rollback procedure documented above
- [ ] Rollback tested in staging environment (before production deployment)
- [ ] Team notified of rollback procedure
- [ ] Migration downgrade tested locally

---

## 10. Acceptance Criteria

All criteria must be met for feature to be considered complete:

### Functional Criteria
- [ ] User can track listening events via POST /listening-events
- [ ] User can view listening history via GET /users/me/listening-history
- [ ] User can subscribe to podcasts via POST /subscriptions
- [ ] User can unsubscribe via DELETE /subscriptions/{podcast_id}
- [ ] User can list subscriptions via GET /users/me/subscriptions
- [ ] Completion rate auto-calculated if not provided
- [ ] Listening history includes podcast and episode titles
- [ ] Pagination works for listening history (limit, offset)
- [ ] Date filters work for listening history (date_from, date_to)
- [ ] Error messages displayed for invalid input
- [ ] Foreign key constraints prevent orphaned records
- [ ] Unique constraints prevent duplicate subscriptions

### Technical Criteria
- [ ] All 5 API endpoints return correct status codes
- [ ] Database schema matches design (3 new tables)
- [ ] All 15 indexes created successfully
- [ ] No console errors or warnings
- [ ] No security vulnerabilities (bandit scan clean)
- [ ] Performance targets met (< 200ms p95)

### Testing Criteria
- [ ] All unit tests pass (20+ tests)
- [ ] All integration tests pass (15+ tests)
- [ ] Test coverage ≥ 85%
- [ ] Manual API testing completed (Postman/curl)
- [ ] Frontend API client tested (5+ tests)

---

## 11. Definition of Done

All items must be checked before feature is considered DONE:

### Code Quality ✅
- [ ] TDD followed (tests written before implementation)
- [ ] All tests pass (100% pass rate)
- [ ] Test coverage ≥ 85% (verified with `pytest --cov`)
- [ ] No linting errors (`ruff check` passes)
- [ ] No type errors (`mypy` passes)
- [ ] No security vulnerabilities (`bandit` scan clean)

### Documentation ✅
- [ ] This design document complete
- [ ] API changes documented in `docs/api-design.md`
- [ ] DB changes documented in `docs/db_datamodel.md`
- [ ] `CLAUDE.md` updated (if new patterns introduced)
- [ ] Code comments added for complex logic
- [ ] Docstrings added for all public functions

### Database ✅
- [ ] Alembic migration created and tested
- [ ] Migration rollback (`downgrade`) tested
- [ ] `docs/db_datamodel.md` updated with 3 new tables
- [ ] Test database schema updated (conftest.py fixtures)
- [ ] Foreign key constraints verified
- [ ] Unique constraints verified
- [ ] Indexes created and verified

### API Alignment ✅
- [ ] Backend endpoints match frontend calls (verified via URL table)
- [ ] `docs/api-design.md` documents all 5 endpoints
- [ ] Request/response schemas match between backend and frontend
- [ ] OpenAPI schema validated (FastAPI auto-generated docs)

### Code Review ✅
- [ ] Implementation prompt created
- [ ] Review prompt created
- [ ] Agent launch prompts created
- [ ] Implementation report generated (by Developer Agent)
- [ ] Code review report generated (by Reviewer Agent)
- [ ] Code review PASSED (zero CRITICAL, zero HIGH issues)
- [ ] All review issues resolved

### Deployment Ready ✅
- [ ] Feature works locally
- [ ] Feature works in test environment
- [ ] Rollback procedure documented and tested
- [ ] Performance requirements met
- [ ] Security requirements met
- [ ] Migration tested forward and backward

---

## Cross-References

### Related Documents
- **Implementation Prompt**: `docs/prompts/F041-Part1-implementation-prompt.md`
- **Review Prompt**: `docs/prompts/F041-Part1-review-prompt.md`
- **Agent Launch**: `docs/prompts/F041-Part1-agent-launch.md`
- **Implementation Report**: `docs/reports/F041-Part1-implementation-report.md` (generated)
- **Code Review Report**: `docs/reports/F041-Part1-code-review-report.md` (generated)

### Related Features
- **Parent Feature**: F041 - Podcast Recommendations (3-part series)
- **Blocks**:
  - F041-Part2: Recommendation Engine (needs listening history data)
  - F041-Part3: Frontend Integration (needs API endpoints)
- **Dependencies**:
  - F020: Complete Phase 2 API Integration (backend operational)
  - F022: Rate Limiting (protects these endpoints)

### Pull Request
- **PR Number**: TBD
- **Git Branch**: `claude/f041-part1-listening-history`
- **Git Commits**: TBD (after implementation)

---

**Document End**
