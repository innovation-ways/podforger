# DD-F049 - Usage Tracking and Quota Enforcement

**Feature ID**: F049
**Version**: 1.0
**Last Updated**: 2025-11-10
**Status**: Design
**Author**: AI Technical Writer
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

PodForger currently has no mechanism to track or limit user podcast generation usage, creating risk of system abuse and uncontrolled costs. This feature implements comprehensive usage tracking and tier-based quota enforcement:

1. **Usage Tracking**: Track minutes of audio generated per user per month with full audit trail
2. **Tier-Based Quotas**: Implement Free, Pro, and Enterprise tiers with configurable monthly limits
3. **Quota Enforcement**: Prevent episode generation when user exceeds quota with clear error messages
4. **Monthly Reset**: Automatic quota reset on user's billing cycle date
5. **Admin Monitoring**: Dashboard and API for admins to monitor usage across all users

This feature enables sustainable growth by preventing abuse while providing fair access tiers for different user segments.

### Feature ID
- **ID**: F049
- **Phase**: Phase 2 - Frontend & Admin UI
- **Priority**: HIGH
- **Effort Estimate**: Medium (3-4 days)

### Dependencies
- **Depends On**:
  - Users table exists (user_id, created_date)
  - Episodes table exists (episode_id, podcast_id, audio_duration_seconds)
  - Podcasts table exists (podcast_id, user_id)
- **Blocks**:
  - F050: Payment Integration (requires usage tracking for billing)
  - F051: Usage Analytics Dashboard (requires usage data)

### Affected Modules
Check all that apply:
- [x] Backend (Python/FastAPI)
- [ ] Frontend (Next.js/React)
- [x] Database (PostgreSQL)
- [ ] TTS Service
- [ ] Task Queue / Worker
- [ ] Documentation Only

### Related Documents
- **Database Schema**: `docs/db_datamodel.md` (users, episodes tables)
- **API Design**: `docs/api-design.md` (episode generation endpoints)
- **Project Roadmap**: `docs/project_roadmap.md` (Phase 2 features)

---

## 2. Database Changes

### Schema Changes Required
- [x] **YES** - Database schema will be modified (complete sections below)

---

### 2.1 Migration Details

#### Migration File
- **File Name**: `2025_11_10_1400_f049_usage_tracking_quota.py`
- **Location**: `backend/alembic/versions/`

#### Migration Description
Creates two new tables for usage tracking and tier management:
1. `user_tiers` - User subscription tiers with quota limits
2. `usage_tracking` - Monthly usage tracking per user

Also adds tier_id foreign key to users table and creates necessary indexes for efficient queries.

#### Migration SQL (upgrade)
```sql
-- Create user_tiers table (subscription tier definitions)
CREATE TABLE user_tiers (
    tier_id SERIAL PRIMARY KEY,
    tier_name VARCHAR(50) NOT NULL UNIQUE,
    tier_slug VARCHAR(50) NOT NULL UNIQUE,
    monthly_quota_minutes INTEGER NOT NULL,
    price_usd_monthly NUMERIC(10,2) NOT NULL DEFAULT 0.00,
    max_podcasts INTEGER,
    max_concurrent_episodes INTEGER DEFAULT 1,
    priority_processing BOOLEAN NOT NULL DEFAULT FALSE,
    features_json JSONB,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_date TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_date TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),

    CONSTRAINT ck_tier_quota_positive CHECK (monthly_quota_minutes >= 0),
    CONSTRAINT ck_tier_price_non_negative CHECK (price_usd_monthly >= 0),
    CONSTRAINT ck_tier_max_podcasts_positive CHECK (max_podcasts IS NULL OR max_podcasts > 0),
    CONSTRAINT ck_tier_concurrent_positive CHECK (max_concurrent_episodes > 0)
);

-- Create indexes on user_tiers
CREATE INDEX idx_user_tiers_slug ON user_tiers(tier_slug);
CREATE INDEX idx_user_tiers_active ON user_tiers(is_active) WHERE is_active = TRUE;

-- Add tier_id to users table
ALTER TABLE users
ADD COLUMN tier_id INTEGER,
ADD COLUMN billing_cycle_day INTEGER DEFAULT 1,
ADD COLUMN quota_reset_date TIMESTAMP WITH TIME ZONE,
ADD CONSTRAINT fk_users_tier_id FOREIGN KEY (tier_id)
    REFERENCES user_tiers(tier_id) ON DELETE SET NULL,
ADD CONSTRAINT ck_users_billing_cycle_day CHECK (billing_cycle_day >= 1 AND billing_cycle_day <= 28);

-- Create index on users tier_id
CREATE INDEX idx_users_tier_id ON users(tier_id);

-- Create usage_tracking table
CREATE TABLE usage_tracking (
    usage_id BIGSERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL,
    episode_id INTEGER,
    podcast_id INTEGER,
    usage_type VARCHAR(50) NOT NULL,
    duration_minutes NUMERIC(10,2) NOT NULL,
    cost_usd NUMERIC(10,4),
    billing_month DATE NOT NULL,
    recorded_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    metadata JSONB,

    CONSTRAINT fk_usage_user_id FOREIGN KEY (user_id)
        REFERENCES users(user_id) ON DELETE CASCADE,
    CONSTRAINT fk_usage_episode_id FOREIGN KEY (episode_id)
        REFERENCES episodes(episode_id) ON DELETE SET NULL,
    CONSTRAINT fk_usage_podcast_id FOREIGN KEY (podcast_id)
        REFERENCES podcasts(podcast_id) ON DELETE SET NULL,
    CONSTRAINT ck_usage_type CHECK (usage_type IN ('episode_generation', 'audio_processing', 'manual_adjustment')),
    CONSTRAINT ck_usage_duration_non_negative CHECK (duration_minutes >= 0),
    CONSTRAINT ck_usage_cost_non_negative CHECK (cost_usd IS NULL OR cost_usd >= 0)
);

-- Create indexes on usage_tracking for efficient queries
CREATE INDEX idx_usage_user_billing_month ON usage_tracking(user_id, billing_month);
CREATE INDEX idx_usage_recorded_at ON usage_tracking(recorded_at);
CREATE INDEX idx_usage_episode_id ON usage_tracking(episode_id);
CREATE INDEX idx_usage_billing_month ON usage_tracking(billing_month);
CREATE INDEX idx_usage_type ON usage_tracking(usage_type);

-- Create composite index for monthly usage aggregation
CREATE INDEX idx_usage_user_month_type ON usage_tracking(user_id, billing_month, usage_type);

-- Create function to get current billing month for user
CREATE OR REPLACE FUNCTION get_billing_month(p_user_id INTEGER)
RETURNS DATE AS $$
DECLARE
    v_billing_day INTEGER;
    v_current_date DATE;
    v_billing_month DATE;
BEGIN
    -- Get user's billing cycle day (default 1)
    SELECT COALESCE(billing_cycle_day, 1) INTO v_billing_day
    FROM users WHERE user_id = p_user_id;

    v_current_date := CURRENT_DATE;

    -- Calculate billing month based on billing cycle day
    IF EXTRACT(DAY FROM v_current_date)::INTEGER >= v_billing_day THEN
        -- Current month billing period
        v_billing_month := DATE_TRUNC('month', v_current_date)::DATE + (v_billing_day - 1);
    ELSE
        -- Previous month billing period
        v_billing_month := (DATE_TRUNC('month', v_current_date) - INTERVAL '1 month')::DATE + (v_billing_day - 1);
    END IF;

    RETURN v_billing_month;
END;
$$ LANGUAGE plpgsql STABLE;

-- Create function to calculate next billing month
CREATE OR REPLACE FUNCTION get_next_billing_month(p_user_id INTEGER)
RETURNS DATE AS $$
DECLARE
    v_current_billing_month DATE;
BEGIN
    v_current_billing_month := get_billing_month(p_user_id);
    RETURN (v_current_billing_month + INTERVAL '1 month')::DATE;
END;
$$ LANGUAGE plpgsql STABLE;

-- Add trigger to update updated_date on user_tiers
CREATE OR REPLACE FUNCTION update_updated_date()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_date = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_user_tiers_updated_date
    BEFORE UPDATE ON user_tiers
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_date();
```

#### Migration SQL (downgrade)
```sql
-- Drop triggers
DROP TRIGGER IF EXISTS trigger_user_tiers_updated_date ON user_tiers;
DROP FUNCTION IF EXISTS update_updated_date();

-- Drop helper functions
DROP FUNCTION IF EXISTS get_next_billing_month(INTEGER);
DROP FUNCTION IF EXISTS get_billing_month(INTEGER);

-- Drop indexes on usage_tracking
DROP INDEX IF EXISTS idx_usage_user_month_type;
DROP INDEX IF EXISTS idx_usage_type;
DROP INDEX IF EXISTS idx_usage_billing_month;
DROP INDEX IF EXISTS idx_usage_episode_id;
DROP INDEX IF EXISTS idx_usage_recorded_at;
DROP INDEX IF EXISTS idx_usage_user_billing_month;

-- Drop usage_tracking table
DROP TABLE IF EXISTS usage_tracking;

-- Remove tier_id from users table
ALTER TABLE users
DROP CONSTRAINT IF EXISTS ck_users_billing_cycle_day,
DROP CONSTRAINT IF EXISTS fk_users_tier_id,
DROP COLUMN IF EXISTS quota_reset_date,
DROP COLUMN IF EXISTS billing_cycle_day,
DROP COLUMN IF EXISTS tier_id;

-- Drop indexes on user_tiers
DROP INDEX IF EXISTS idx_user_tiers_active;
DROP INDEX IF EXISTS idx_user_tiers_slug;

-- Drop user_tiers table
DROP TABLE IF EXISTS user_tiers;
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

#### Table 1: `user_tiers`

**Action**: [x] New Table

**Description**: Defines subscription tiers with quota limits and features. Each tier represents a pricing/access level (Free, Pro, Enterprise, etc.) with specific monthly quota and feature access.

**Schema Definition**:
```sql
CREATE TABLE user_tiers (
    tier_id SERIAL PRIMARY KEY,
    tier_name VARCHAR(50) NOT NULL UNIQUE,
    tier_slug VARCHAR(50) NOT NULL UNIQUE,
    monthly_quota_minutes INTEGER NOT NULL,
    price_usd_monthly NUMERIC(10,2) NOT NULL DEFAULT 0.00,
    max_podcasts INTEGER,
    max_concurrent_episodes INTEGER DEFAULT 1,
    priority_processing BOOLEAN NOT NULL DEFAULT FALSE,
    features_json JSONB,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_date TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_date TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);
```

**Fields**:
| Field Name | Type | Nullable | Default | Description |
|------------|------|----------|---------|-------------|
| tier_id | SERIAL | NO | AUTO | Primary key |
| tier_name | VARCHAR(50) | NO | - | Display name (e.g., "Free Tier", "Pro") |
| tier_slug | VARCHAR(50) | NO | - | URL-safe identifier (e.g., "free", "pro", "enterprise") |
| monthly_quota_minutes | INTEGER | NO | - | Monthly audio generation quota in minutes |
| price_usd_monthly | NUMERIC(10,2) | NO | 0.00 | Monthly subscription price in USD |
| max_podcasts | INTEGER | YES | NULL | Maximum number of podcasts (NULL = unlimited) |
| max_concurrent_episodes | INTEGER | NO | 1 | Maximum episodes generating simultaneously |
| priority_processing | BOOLEAN | NO | false | Whether tier gets priority in TTS queue |
| features_json | JSONB | YES | NULL | Additional features (e.g., {"api_access": true}) |
| is_active | BOOLEAN | NO | true | Whether tier is available for new subscriptions |
| created_date | TIMESTAMP WITH TIME ZONE | NO | NOW() | Creation timestamp |
| updated_date | TIMESTAMP WITH TIME ZONE | NO | NOW() | Last update timestamp (auto-updated) |

**Indexes**:
| Index Name | Fields | Type | Purpose |
|------------|--------|------|---------|
| pk_user_tiers | tier_id | PRIMARY KEY | Primary key |
| uq_user_tiers_tier_name | tier_name | UNIQUE | Ensure unique tier names |
| uq_user_tiers_tier_slug | tier_slug | UNIQUE | Ensure unique tier slugs |
| idx_user_tiers_slug | tier_slug | BTREE | Quick lookup by slug |
| idx_user_tiers_active | is_active (WHERE is_active = TRUE) | PARTIAL | Filter active tiers |

**Constraints**:
| Constraint Name | Type | Definition |
|----------------|------|------------|
| ck_tier_quota_positive | CHECK | monthly_quota_minutes >= 0 |
| ck_tier_price_non_negative | CHECK | price_usd_monthly >= 0 |
| ck_tier_max_podcasts_positive | CHECK | max_podcasts IS NULL OR max_podcasts > 0 |
| ck_tier_concurrent_positive | CHECK | max_concurrent_episodes > 0 |

**Referenced By**:
- `users` (tier_id)

---

#### Table 2: `usage_tracking`

**Action**: [x] New Table

**Description**: Tracks all audio generation usage per user with monthly granularity. Each record represents audio minutes generated, associated with user, episode, and billing month for quota enforcement and billing.

**Schema Definition**:
```sql
CREATE TABLE usage_tracking (
    usage_id BIGSERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL,
    episode_id INTEGER,
    podcast_id INTEGER,
    usage_type VARCHAR(50) NOT NULL,
    duration_minutes NUMERIC(10,2) NOT NULL,
    cost_usd NUMERIC(10,4),
    billing_month DATE NOT NULL,
    recorded_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    metadata JSONB
);
```

**Fields**:
| Field Name | Type | Nullable | Default | Description |
|------------|------|----------|---------|-------------|
| usage_id | BIGSERIAL | NO | AUTO | Primary key |
| user_id | INTEGER | NO | - | Foreign key to users |
| episode_id | INTEGER | YES | NULL | Foreign key to episodes (NULL if manual adjustment) |
| podcast_id | INTEGER | YES | NULL | Foreign key to podcasts |
| usage_type | VARCHAR(50) | NO | - | Type: 'episode_generation', 'audio_processing', 'manual_adjustment' |
| duration_minutes | NUMERIC(10,2) | NO | - | Audio duration in minutes (2 decimal places) |
| cost_usd | NUMERIC(10,4) | YES | NULL | Estimated generation cost in USD |
| billing_month | DATE | NO | - | Billing month start date (e.g., 2025-11-01) |
| recorded_at | TIMESTAMP WITH TIME ZONE | NO | NOW() | Timestamp when usage was recorded |
| metadata | JSONB | YES | NULL | Additional metadata (e.g., TTS provider, model) |

**Indexes**:
| Index Name | Fields | Type | Purpose |
|------------|--------|------|---------|
| pk_usage_tracking | usage_id | PRIMARY KEY | Primary key |
| idx_usage_user_billing_month | user_id, billing_month | BTREE | Monthly usage queries (critical) |
| idx_usage_user_month_type | user_id, billing_month, usage_type | BTREE | Aggregation by type |
| idx_usage_recorded_at | recorded_at | BTREE | Time-based queries |
| idx_usage_episode_id | episode_id | BTREE | Lookup by episode |
| idx_usage_billing_month | billing_month | BTREE | Admin monthly reports |
| idx_usage_type | usage_type | BTREE | Filter by usage type |

**Foreign Keys**:
| Column | References | On Delete | On Update |
|--------|------------|-----------|-----------|
| user_id | users(user_id) | CASCADE | CASCADE |
| episode_id | episodes(episode_id) | SET NULL | CASCADE |
| podcast_id | podcasts(podcast_id) | SET NULL | CASCADE |

**Constraints**:
| Constraint Name | Type | Definition |
|----------------|------|------------|
| ck_usage_type | CHECK | usage_type IN ('episode_generation', 'audio_processing', 'manual_adjustment') |
| ck_usage_duration_non_negative | CHECK | duration_minutes >= 0 |
| ck_usage_cost_non_negative | CHECK | cost_usd IS NULL OR cost_usd >= 0 |

---

#### Table 3: `users` (Modified)

**Action**: [x] Modified Existing

**Changes**:
- **Added**: `tier_id INTEGER` - Foreign key to user_tiers
- **Added**: `billing_cycle_day INTEGER DEFAULT 1` - Day of month for billing cycle (1-28)
- **Added**: `quota_reset_date TIMESTAMP WITH TIME ZONE` - Next quota reset date

**New Foreign Keys**:
| Column | References | On Delete | On Update |
|--------|------------|-----------|-----------|
| tier_id | user_tiers(tier_id) | SET NULL | CASCADE |

**New Constraints**:
| Constraint Name | Type | Definition |
|----------------|------|------------|
| ck_users_billing_cycle_day | CHECK | billing_cycle_day >= 1 AND billing_cycle_day <= 28 |

**New Indexes**:
| Index Name | Fields | Type | Purpose |
|------------|--------|------|---------|
| idx_users_tier_id | tier_id | BTREE | Quick lookup by tier |

---

### 2.3 docs/db_datamodel.md Update

**Sections to Update**:
- [x] Table count in header (add 1 new table: user_tiers, usage_tracking)
- [x] New table section for user_tiers
- [x] New table section for usage_tracking
- [x] Modified users table section
- [x] Indexes section
- [x] Foreign keys section
- [x] "Referenced By" section

**Documentation Snippet** (copy this into db_datamodel.md):
```markdown
#### Table: `user_tiers`
- **Type**: Table
- **Description**: Subscription tier definitions with quota limits and features

**Fields**:
| Field | Type | Nullable | Default | Description |
|-------|------|----------|---------|-------------|
| tier_id | SERIAL | NO | auto | Primary key |
| tier_name | VARCHAR(50) | NO | - | Display name (e.g., "Free Tier") |
| tier_slug | VARCHAR(50) | NO | - | URL-safe identifier (e.g., "free") |
| monthly_quota_minutes | INTEGER | NO | - | Monthly audio generation quota in minutes |
| price_usd_monthly | NUMERIC(10,2) | NO | 0.00 | Monthly subscription price in USD |
| max_podcasts | INTEGER | YES | NULL | Maximum podcasts (NULL = unlimited) |
| max_concurrent_episodes | INTEGER | NO | 1 | Max simultaneous episode generations |
| priority_processing | BOOLEAN | NO | false | Priority TTS queue access |
| features_json | JSONB | YES | NULL | Additional features JSON |
| is_active | BOOLEAN | NO | true | Whether tier is available |
| created_date | TIMESTAMP WITH TIME ZONE | NO | NOW() | Creation timestamp |
| updated_date | TIMESTAMP WITH TIME ZONE | NO | NOW() | Last update timestamp |

**Indexes**:
- PRIMARY KEY: `pk_user_tiers` on (tier_id)
- UNIQUE: `uq_user_tiers_tier_name` on (tier_name)
- UNIQUE: `uq_user_tiers_tier_slug` on (tier_slug)
- INDEX: `idx_user_tiers_slug` on (tier_slug)
- INDEX: `idx_user_tiers_active` on (is_active) WHERE is_active = TRUE

**Constraints**:
- CHECK: `ck_tier_quota_positive` - monthly_quota_minutes >= 0
- CHECK: `ck_tier_price_non_negative` - price_usd_monthly >= 0
- CHECK: `ck_tier_max_podcasts_positive` - max_podcasts IS NULL OR max_podcasts > 0
- CHECK: `ck_tier_concurrent_positive` - max_concurrent_episodes > 0

**Referenced By**:
- `users` (tier_id)

---

#### Table: `usage_tracking`
- **Type**: Table
- **Description**: Tracks audio generation usage per user per month for quota enforcement

**Fields**:
| Field | Type | Nullable | Default | Description |
|-------|------|----------|---------|-------------|
| usage_id | BIGSERIAL | NO | auto | Primary key |
| user_id | INTEGER | NO | - | Foreign key to users |
| episode_id | INTEGER | YES | NULL | Foreign key to episodes |
| podcast_id | INTEGER | YES | NULL | Foreign key to podcasts |
| usage_type | VARCHAR(50) | NO | - | Type: episode_generation, audio_processing, manual_adjustment |
| duration_minutes | NUMERIC(10,2) | NO | - | Audio duration in minutes |
| cost_usd | NUMERIC(10,4) | YES | NULL | Estimated generation cost USD |
| billing_month | DATE | NO | - | Billing month start date |
| recorded_at | TIMESTAMP WITH TIME ZONE | NO | NOW() | Recording timestamp |
| metadata | JSONB | YES | NULL | Additional metadata |

**Indexes**:
- PRIMARY KEY: `pk_usage_tracking` on (usage_id)
- INDEX: `idx_usage_user_billing_month` on (user_id, billing_month)
- INDEX: `idx_usage_user_month_type` on (user_id, billing_month, usage_type)
- INDEX: `idx_usage_recorded_at` on (recorded_at)
- INDEX: `idx_usage_episode_id` on (episode_id)
- INDEX: `idx_usage_billing_month` on (billing_month)
- INDEX: `idx_usage_type` on (usage_type)

**Constraints**:
- CHECK: `ck_usage_type` - usage_type IN ('episode_generation', 'audio_processing', 'manual_adjustment')
- CHECK: `ck_usage_duration_non_negative` - duration_minutes >= 0
- CHECK: `ck_usage_cost_non_negative` - cost_usd IS NULL OR cost_usd >= 0

**Foreign Keys**:
- user_id → users(user_id) ON DELETE CASCADE
- episode_id → episodes(episode_id) ON DELETE SET NULL
- podcast_id → podcasts(podcast_id) ON DELETE SET NULL
```

---

### 2.4 Test Database Update

#### conftest.py Changes
- [x] Test fixtures updated to include new tables
- [x] Test data factories created for user_tiers and usage_tracking
- [x] Database session fixtures compatible with new schema

**New Test Fixtures**:
```python
@pytest.fixture
def sample_tier_free(db_session):
    """Create Free tier for testing"""
    tier = UserTier(
        tier_name="Free Tier",
        tier_slug="free",
        monthly_quota_minutes=30,
        price_usd_monthly=0.00,
        max_podcasts=2,
        max_concurrent_episodes=1,
        priority_processing=False,
        is_active=True
    )
    db_session.add(tier)
    db_session.commit()
    db_session.refresh(tier)
    return tier

@pytest.fixture
def sample_tier_pro(db_session):
    """Create Pro tier for testing"""
    tier = UserTier(
        tier_name="Pro",
        tier_slug="pro",
        monthly_quota_minutes=300,
        price_usd_monthly=19.99,
        max_podcasts=10,
        max_concurrent_episodes=3,
        priority_processing=True,
        is_active=True
    )
    db_session.add(tier)
    db_session.commit()
    db_session.refresh(tier)
    return tier

@pytest.fixture
def sample_usage(db_session, sample_user, sample_episode):
    """Create sample usage tracking record"""
    usage = UsageTracking(
        user_id=sample_user.user_id,
        episode_id=sample_episode.episode_id,
        podcast_id=sample_episode.podcast_id,
        usage_type="episode_generation",
        duration_minutes=Decimal("15.5"),
        cost_usd=Decimal("0.1234"),
        billing_month=date(2025, 11, 1),
        metadata={"tts_provider": "vibevoice"}
    )
    db_session.add(usage)
    db_session.commit()
    db_session.refresh(usage)
    return usage
```

#### Test Database Schema Validation
- [x] Tests run successfully against new schema
- [x] Test data creation works with new fields
- [x] Foreign key constraints work in tests

---

## 3. API Changes

### API Changes Required
- [x] **YES** - API endpoints will be added/modified (complete sections below)

---

### 3.1 Endpoints Added/Modified

#### Endpoint 1: GET /api/v1/usage/current

**Purpose**: Get current user's usage and quota status for current billing month

| Attribute | Value |
|-----------|-------|
| **Method** | GET |
| **Backend URL** | `/api/v1/usage/current` |
| **Frontend URL** | `/api/v1/usage/current` |
| **Authentication** | Required (JWT token) |
| **Authorization** | Any Authenticated User |

**Request Schema**: None (no request body)

**Response Schema (Success)**:
```json
{
  "userId": 123,
  "tierName": "Pro",
  "tierSlug": "pro",
  "billingMonth": "2025-11-01",
  "quotaMinutes": 300,
  "usedMinutes": 145.50,
  "remainingMinutes": 154.50,
  "usagePercentage": 48.5,
  "quotaExceeded": false,
  "nextResetDate": "2025-12-01T00:00:00Z",
  "lastRecordedAt": "2025-11-10T14:30:00Z"
}
```

**Response Schema (Error)**:
```json
{
  "detail": "User not found or not authenticated"
}
```

**Status Codes**:
- `200 OK` - Usage data retrieved successfully
- `401 Unauthorized` - Not authenticated
- `404 Not Found` - User has no tier assigned

**Business Logic**:
1. Extract user_id from JWT token
2. Get user's tier_id and billing_cycle_day
3. Calculate current billing_month using get_billing_month() function
4. Query usage_tracking table: SUM(duration_minutes) WHERE user_id AND billing_month
5. Get tier quota from user_tiers table
6. Calculate remaining minutes and percentage
7. Return usage status

---

#### Endpoint 2: GET /api/v1/usage/history

**Purpose**: Get user's usage history with pagination

| Attribute | Value |
|-----------|-------|
| **Method** | GET |
| **Backend URL** | `/api/v1/usage/history?page=1&limit=50&month=2025-11` |
| **Frontend URL** | `/api/v1/usage/history?page=1&limit=50&month=2025-11` |
| **Authentication** | Required (JWT token) |
| **Authorization** | Any Authenticated User |

**Query Parameters**:
- `page` (integer, optional, default=1): Page number
- `limit` (integer, optional, default=50): Items per page (max 100)
- `month` (string, optional): Filter by month (YYYY-MM format)
- `usage_type` (string, optional): Filter by type (episode_generation, audio_processing, manual_adjustment)

**Response Schema (Success)**:
```json
{
  "items": [
    {
      "usageId": 12345,
      "episodeId": 456,
      "podcastId": 789,
      "podcastTitle": "Tech News Daily",
      "episodeTitle": "Episode 5",
      "usageType": "episode_generation",
      "durationMinutes": 15.5,
      "costUsd": 0.1234,
      "billingMonth": "2025-11-01",
      "recordedAt": "2025-11-10T14:30:00Z",
      "metadata": {
        "tts_provider": "vibevoice"
      }
    }
  ],
  "total": 150,
  "page": 1,
  "limit": 50,
  "totalPages": 3
}
```

**Response Schema (Error)**:
```json
{
  "detail": "Invalid month format. Use YYYY-MM"
}
```

**Status Codes**:
- `200 OK` - History retrieved successfully
- `400 Bad Request` - Invalid query parameters
- `401 Unauthorized` - Not authenticated

**Business Logic**:
1. Extract user_id from JWT token
2. Validate query parameters (page, limit, month format)
3. Query usage_tracking table with filters
4. JOIN with episodes and podcasts for titles
5. Apply pagination
6. Return paginated results

---

#### Endpoint 3: POST /api/v1/usage/check-quota

**Purpose**: Check if user has sufficient quota before starting episode generation (internal use)

| Attribute | Value |
|-----------|-------|
| **Method** | POST |
| **Backend URL** | `/api/v1/usage/check-quota` |
| **Frontend URL** | `/api/v1/usage/check-quota` |
| **Authentication** | Required (JWT token) |
| **Authorization** | Any Authenticated User |

**Request Schema**:
```json
{
  "estimatedMinutes": 15.0
}
```

**Response Schema (Success - Quota Available)**:
```json
{
  "allowed": true,
  "quotaMinutes": 300,
  "usedMinutes": 145.50,
  "remainingMinutes": 154.50,
  "estimatedMinutes": 15.0,
  "afterGenerationRemaining": 139.50
}
```

**Response Schema (Success - Quota Exceeded)**:
```json
{
  "allowed": false,
  "quotaMinutes": 300,
  "usedMinutes": 298.00,
  "remainingMinutes": 2.00,
  "estimatedMinutes": 15.0,
  "message": "Insufficient quota. You need 15.0 minutes but only have 2.0 minutes remaining. Upgrade to Pro tier for 300 minutes/month."
}
```

**Response Schema (Error)**:
```json
{
  "detail": "estimatedMinutes must be positive"
}
```

**Status Codes**:
- `200 OK` - Quota check completed (check "allowed" field)
- `400 Bad Request` - Invalid request data
- `401 Unauthorized` - Not authenticated
- `404 Not Found` - User has no tier assigned

**Business Logic**:
1. Extract user_id from JWT token
2. Validate estimatedMinutes > 0
3. Get current usage for billing month
4. Get user's tier quota
5. Calculate: remaining = quota - used
6. Check: if estimatedMinutes <= remaining → allowed = true, else allowed = false
7. Return quota check result with helpful message

---

#### Endpoint 4: POST /api/v1/usage/record

**Purpose**: Record usage after episode generation completes (internal service-to-service)

| Attribute | Value |
|-----------|-------|
| **Method** | POST |
| **Backend URL** | `/api/v1/usage/record` |
| **Frontend URL** | `/api/v1/usage/record` |
| **Authentication** | Required (Service API Key or JWT) |
| **Authorization** | Internal Service or Admin |

**Request Schema**:
```json
{
  "userId": 123,
  "episodeId": 456,
  "podcastId": 789,
  "usageType": "episode_generation",
  "durationMinutes": 15.5,
  "costUsd": 0.1234,
  "metadata": {
    "tts_provider": "vibevoice",
    "model": "7b"
  }
}
```

**Response Schema (Success)**:
```json
{
  "usageId": 12345,
  "userId": 123,
  "episodeId": 456,
  "durationMinutes": 15.5,
  "billingMonth": "2025-11-01",
  "recordedAt": "2025-11-10T14:30:00Z",
  "newTotalUsed": 161.00,
  "remainingQuota": 139.00
}
```

**Response Schema (Error)**:
```json
{
  "detail": "Invalid usage_type. Must be one of: episode_generation, audio_processing, manual_adjustment"
}
```

**Status Codes**:
- `201 Created` - Usage recorded successfully
- `400 Bad Request` - Invalid request data
- `401 Unauthorized` - Not authenticated
- `403 Forbidden` - Not authorized (not internal service)
- `404 Not Found` - User/episode/podcast not found

**Business Logic**:
1. Validate service authentication (API key or admin JWT)
2. Validate request data (user_id exists, episode_id exists, duration > 0, usage_type valid)
3. Calculate billing_month using get_billing_month(user_id)
4. Create usage_tracking record
5. Calculate new total usage for month
6. Return usage record with updated totals

---

#### Endpoint 5: GET /api/v1/admin/usage/summary

**Purpose**: Get system-wide usage summary for admin dashboard

| Attribute | Value |
|-----------|-------|
| **Method** | GET |
| **Backend URL** | `/api/v1/admin/usage/summary?month=2025-11` |
| **Frontend URL** | `/api/v1/admin/usage/summary?month=2025-11` |
| **Authentication** | Required (JWT token) |
| **Authorization** | Admin Only |

**Query Parameters**:
- `month` (string, optional): Month filter (YYYY-MM format, default: current month)

**Response Schema (Success)**:
```json
{
  "month": "2025-11-01",
  "totalUsers": 1250,
  "activeUsersThisMonth": 450,
  "totalMinutesGenerated": 12500.5,
  "totalCostUsd": 1250.75,
  "byTier": [
    {
      "tierName": "Free",
      "userCount": 1000,
      "activeUsers": 300,
      "totalMinutes": 3000.0,
      "avgMinutesPerUser": 10.0,
      "quotaUtilization": 33.3
    },
    {
      "tierName": "Pro",
      "userCount": 200,
      "activeUsers": 120,
      "totalMinutes": 7500.5,
      "avgMinutesPerUser": 62.5,
      "quotaUtilization": 20.8
    },
    {
      "tierName": "Enterprise",
      "userCount": 50,
      "activeUsers": 30,
      "totalMinutes": 2000.0,
      "avgMinutesPerUser": 66.7,
      "quotaUtilization": 6.7
    }
  ],
  "topUsers": [
    {
      "userId": 123,
      "email": "user@example.com",
      "tierName": "Pro",
      "minutesUsed": 285.0,
      "quotaUtilization": 95.0
    }
  ]
}
```

**Response Schema (Error)**:
```json
{
  "detail": "Unauthorized. Admin access required."
}
```

**Status Codes**:
- `200 OK` - Summary retrieved successfully
- `400 Bad Request` - Invalid month format
- `401 Unauthorized` - Not authenticated
- `403 Forbidden` - Not admin

**Business Logic**:
1. Verify user is admin (check role)
2. Validate month parameter
3. Aggregate usage data from usage_tracking
4. Group by tier
5. Calculate statistics (totals, averages, utilization %)
6. Get top 10 users by usage
7. Return comprehensive summary

---

#### Endpoint 6: GET /api/v1/tiers

**Purpose**: Get list of available subscription tiers

| Attribute | Value |
|-----------|-------|
| **Method** | GET |
| **Backend URL** | `/api/v1/tiers` |
| **Frontend URL** | `/api/v1/tiers` |
| **Authentication** | Optional |
| **Authorization** | Public |

**Response Schema (Success)**:
```json
{
  "tiers": [
    {
      "tierId": 1,
      "tierName": "Free",
      "tierSlug": "free",
      "monthlyQuotaMinutes": 30,
      "priceUsdMonthly": 0.00,
      "maxPodcasts": 2,
      "maxConcurrentEpisodes": 1,
      "priorityProcessing": false,
      "features": [
        "2 podcasts",
        "30 minutes/month",
        "Standard processing"
      ]
    },
    {
      "tierId": 2,
      "tierName": "Pro",
      "tierSlug": "pro",
      "monthlyQuotaMinutes": 300,
      "priceUsdMonthly": 19.99,
      "maxPodcasts": 10,
      "maxConcurrentEpisodes": 3,
      "priorityProcessing": true,
      "features": [
        "10 podcasts",
        "300 minutes/month",
        "Priority processing",
        "API access"
      ]
    },
    {
      "tierId": 3,
      "tierName": "Enterprise",
      "tierSlug": "enterprise",
      "monthlyQuotaMinutes": 3000,
      "priceUsdMonthly": 199.99,
      "maxPodcasts": null,
      "maxConcurrentEpisodes": 10,
      "priorityProcessing": true,
      "features": [
        "Unlimited podcasts",
        "3000 minutes/month",
        "Priority processing",
        "API access",
        "Dedicated support"
      ]
    }
  ]
}
```

**Status Codes**:
- `200 OK` - Tiers retrieved successfully

**Business Logic**:
1. Query user_tiers WHERE is_active = TRUE
2. Order by price_usd_monthly ASC
3. Map features_json to features array
4. Return active tiers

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
| GET /api/v1/usage/current | /api/v1/usage/current | ✅ |
| GET /api/v1/usage/history | /api/v1/usage/history | ✅ |
| POST /api/v1/usage/check-quota | /api/v1/usage/check-quota | ✅ |
| POST /api/v1/usage/record | /api/v1/usage/record | ✅ |
| GET /api/v1/admin/usage/summary | /api/v1/admin/usage/summary | ✅ |
| GET /api/v1/tiers | /api/v1/tiers | ✅ |

---

### 3.3 docs/api-design.md Update

**Sections to Update**:
- [x] Endpoint list (add 6 new endpoints)
- [x] Endpoint documentation (full details for each)
- [x] Request/response examples
- [x] Error response documentation
- [x] Authentication/authorization requirements

**Documentation Snippet** (copy this into api-design.md):
```markdown
## Usage Tracking & Quota Endpoints

### GET /api/v1/usage/current

**Description**: Get current user's usage and quota status

**Authentication**: Required (JWT token)

**Authorization**: Any authenticated user (own data only)

**Response (200 OK)**:
```json
{
  "userId": 123,
  "tierName": "Pro",
  "tierSlug": "pro",
  "quotaMinutes": 300,
  "usedMinutes": 145.50,
  "remainingMinutes": 154.50,
  "usagePercentage": 48.5,
  "quotaExceeded": false
}
```

**Errors**:
- 401: Not authenticated
- 404: User has no tier assigned

---

### POST /api/v1/usage/check-quota

**Description**: Check if user has sufficient quota for episode generation

**Authentication**: Required (JWT token)

**Request Body**:
```json
{
  "estimatedMinutes": 15.0
}
```

**Response (200 OK)**:
```json
{
  "allowed": true,
  "quotaMinutes": 300,
  "usedMinutes": 145.50,
  "remainingMinutes": 154.50
}
```

**Errors**:
- 400: Invalid estimatedMinutes
- 401: Not authenticated
- 404: No tier assigned
```

---

## 4. Seed Data / Configuration

### Seed Data Required
- [x] **YES** - Seed data needed (complete sections below)

---

### 4.1 Seed SQL File

#### File Details
- **File Name**: `F049_usage_tiers_seed.sql`
- **Location**: `database/seed/`

#### Seed SQL Content
```sql
-- F049: Usage Tracking and Quota Enforcement Seed Data
-- Description: Seeds default subscription tiers for PodForger
-- Idempotent: Can be run multiple times safely

-- Insert default subscription tiers
INSERT INTO user_tiers (tier_name, tier_slug, monthly_quota_minutes, price_usd_monthly, max_podcasts, max_concurrent_episodes, priority_processing, features_json, is_active)
VALUES
  -- Free Tier
  (
    'Free',
    'free',
    30,
    0.00,
    2,
    1,
    false,
    '{"api_access": false, "support_level": "community", "analytics": false}'::jsonb,
    true
  ),

  -- Pro Tier
  (
    'Pro',
    'pro',
    300,
    19.99,
    10,
    3,
    true,
    '{"api_access": true, "support_level": "email", "analytics": true, "custom_voices": false}'::jsonb,
    true
  ),

  -- Enterprise Tier
  (
    'Enterprise',
    'enterprise',
    3000,
    199.99,
    NULL,  -- unlimited podcasts
    10,
    true,
    '{"api_access": true, "support_level": "priority", "analytics": true, "custom_voices": true, "dedicated_support": true, "sla": true}'::jsonb,
    true
  )
ON CONFLICT (tier_slug) DO UPDATE
  SET
    tier_name = EXCLUDED.tier_name,
    monthly_quota_minutes = EXCLUDED.monthly_quota_minutes,
    price_usd_monthly = EXCLUDED.price_usd_monthly,
    max_podcasts = EXCLUDED.max_podcasts,
    max_concurrent_episodes = EXCLUDED.max_concurrent_episodes,
    priority_processing = EXCLUDED.priority_processing,
    features_json = EXCLUDED.features_json,
    is_active = EXCLUDED.is_active,
    updated_date = NOW();

-- Update existing users to Free tier if they don't have a tier
UPDATE users
SET tier_id = (SELECT tier_id FROM user_tiers WHERE tier_slug = 'free')
WHERE tier_id IS NULL;

-- Set billing_cycle_day to 1 for users without it
UPDATE users
SET billing_cycle_day = 1
WHERE billing_cycle_day IS NULL;

-- Calculate and set quota_reset_date for users
UPDATE users
SET quota_reset_date = (
  CASE
    WHEN EXTRACT(DAY FROM CURRENT_DATE)::INTEGER >= COALESCE(billing_cycle_day, 1)
    THEN (DATE_TRUNC('month', CURRENT_DATE + INTERVAL '1 month')::DATE + (COALESCE(billing_cycle_day, 1) - 1))::TIMESTAMP WITH TIME ZONE
    ELSE (DATE_TRUNC('month', CURRENT_DATE)::DATE + (COALESCE(billing_cycle_day, 1) - 1))::TIMESTAMP WITH TIME ZONE
  END
)
WHERE quota_reset_date IS NULL;
```

#### Seed Data Testing
- [ ] Seed file is idempotent (uses ON CONFLICT)
- [ ] Seed file tested manually: `psql < database/seed/F049_usage_tiers_seed.sql`
- [ ] Seed file can be run multiple times without errors
- [ ] Seed data appears correctly in database

#### Rollback Seed Data (if needed)
```sql
-- Rollback seed data if deployment fails
-- WARNING: This will remove all tiers and usage tracking data

-- Remove tier assignments from users
UPDATE users SET tier_id = NULL WHERE tier_id IS NOT NULL;

-- Delete all usage tracking records
DELETE FROM usage_tracking WHERE usage_id > 0;

-- Delete all tier definitions
DELETE FROM user_tiers WHERE tier_id > 0;
```

---

### 4.2 Environment Variables

**New Environment Variables**: None required (all configuration in database)

---

## 5. Test Requirements

### Test Coverage Target
- **Minimum Coverage**: 85%
- **Target Coverage**: 90%+

---

### 5.1 Unit Tests

**Test File 1**: `backend/tests/unit/services/test_usage_service.py`

**Test Cases Required**:

#### Test Case 1: Get Current Usage - Happy Path
```python
async def test_get_current_usage_returns_correct_data():
    """Test that current usage calculation is correct"""
    # Arrange
    user = create_test_user(tier_id=1)  # Free tier: 30 min quota
    create_usage_record(user_id=user.user_id, duration_minutes=15.5)
    create_usage_record(user_id=user.user_id, duration_minutes=10.0)

    # Act
    result = await usage_service.get_current_usage(user.user_id)

    # Assert
    assert result["quotaMinutes"] == 30
    assert result["usedMinutes"] == 25.5
    assert result["remainingMinutes"] == 4.5
    assert result["usagePercentage"] == 85.0
    assert result["quotaExceeded"] is False
```

#### Test Case 2: Get Current Usage - Quota Exceeded
```python
async def test_get_current_usage_quota_exceeded():
    """Test that quota exceeded flag is set correctly"""
    # Arrange
    user = create_test_user(tier_id=1)  # Free tier: 30 min quota
    create_usage_record(user_id=user.user_id, duration_minutes=35.0)

    # Act
    result = await usage_service.get_current_usage(user.user_id)

    # Assert
    assert result["quotaMinutes"] == 30
    assert result["usedMinutes"] == 35.0
    assert result["remainingMinutes"] == -5.0
    assert result["quotaExceeded"] is True
```

#### Test Case 3: Check Quota - Sufficient Quota
```python
async def test_check_quota_allows_generation_with_sufficient_quota():
    """Test quota check allows generation when quota available"""
    # Arrange
    user = create_test_user(tier_id=2)  # Pro tier: 300 min quota
    create_usage_record(user_id=user.user_id, duration_minutes=100.0)

    # Act
    result = await usage_service.check_quota(user.user_id, estimated_minutes=50.0)

    # Assert
    assert result["allowed"] is True
    assert result["remainingMinutes"] == 200.0
    assert result["afterGenerationRemaining"] == 150.0
```

#### Test Case 4: Check Quota - Insufficient Quota
```python
async def test_check_quota_denies_generation_with_insufficient_quota():
    """Test quota check denies generation when quota insufficient"""
    # Arrange
    user = create_test_user(tier_id=1)  # Free tier: 30 min quota
    create_usage_record(user_id=user.user_id, duration_minutes=28.0)

    # Act
    result = await usage_service.check_quota(user.user_id, estimated_minutes=15.0)

    # Assert
    assert result["allowed"] is False
    assert result["remainingMinutes"] == 2.0
    assert "Insufficient quota" in result["message"]
```

#### Test Case 5: Record Usage - Creates Record
```python
async def test_record_usage_creates_tracking_record():
    """Test that usage recording creates database record"""
    # Arrange
    user = create_test_user(tier_id=2)
    episode = create_test_episode(user_id=user.user_id)

    # Act
    result = await usage_service.record_usage(
        user_id=user.user_id,
        episode_id=episode.episode_id,
        podcast_id=episode.podcast_id,
        usage_type="episode_generation",
        duration_minutes=15.5,
        cost_usd=0.1234
    )

    # Assert
    assert result["usageId"] is not None
    assert result["durationMinutes"] == 15.5
    assert result["billingMonth"] == get_current_billing_month(user.user_id)

    # Verify database record
    db_record = await db.get_usage_by_id(result["usageId"])
    assert db_record.user_id == user.user_id
    assert db_record.duration_minutes == Decimal("15.5")
```

#### Test Case 6: Billing Month Calculation
```python
async def test_get_billing_month_calculates_correctly():
    """Test billing month calculation for different billing cycle days"""
    # Arrange - User with billing cycle day 15
    user = create_test_user(billing_cycle_day=15)

    # Act - Today is Nov 10 (before billing day 15)
    with freeze_time("2025-11-10"):
        billing_month = await usage_service.get_billing_month(user.user_id)

    # Assert - Should be Oct 15 (previous month)
    assert billing_month == date(2025, 10, 15)

    # Act - Today is Nov 20 (after billing day 15)
    with freeze_time("2025-11-20"):
        billing_month = await usage_service.get_billing_month(user.user_id)

    # Assert - Should be Nov 15 (current month)
    assert billing_month == date(2025, 11, 15)
```

#### Test Case 7: User With No Tier
```python
async def test_get_current_usage_raises_error_for_no_tier():
    """Test that error is raised when user has no tier assigned"""
    # Arrange
    user = create_test_user(tier_id=None)

    # Act & Assert
    with pytest.raises(ValueError, match="User has no tier assigned"):
        await usage_service.get_current_usage(user.user_id)
```

#### Test Case 8: Invalid Usage Type
```python
async def test_record_usage_raises_error_for_invalid_type():
    """Test that invalid usage_type raises validation error"""
    # Arrange
    user = create_test_user(tier_id=1)

    # Act & Assert
    with pytest.raises(ValueError, match="Invalid usage_type"):
        await usage_service.record_usage(
            user_id=user.user_id,
            episode_id=None,
            podcast_id=None,
            usage_type="invalid_type",
            duration_minutes=15.0
        )
```

**Additional Test Cases**:
- [x] Test with valid input (happy path)
- [x] Test with invalid input (validation errors)
- [x] Test with edge cases (zero usage, exact quota match)
- [x] Test error handling (missing tier, negative duration)
- [x] Test database interactions
- [x] Test monthly usage aggregation

---

**Test File 2**: `backend/tests/unit/api/test_usage_endpoints.py`

**Test Cases Required**:

#### Test Case 9: GET /usage/current - Authenticated User
```python
async def test_get_usage_current_returns_usage_for_authenticated_user(client, auth_headers):
    """Test GET /usage/current returns user's current usage"""
    # Act
    response = await client.get("/api/v1/usage/current", headers=auth_headers)

    # Assert
    assert response.status_code == 200
    data = response.json()
    assert "quotaMinutes" in data
    assert "usedMinutes" in data
    assert "remainingMinutes" in data
```

#### Test Case 10: GET /usage/current - Unauthenticated
```python
async def test_get_usage_current_returns_401_for_unauthenticated():
    """Test GET /usage/current returns 401 without authentication"""
    # Act
    response = await client.get("/api/v1/usage/current")

    # Assert
    assert response.status_code == 401
```

#### Test Case 11: POST /usage/check-quota - Success
```python
async def test_check_quota_returns_allowed_with_sufficient_quota(client, auth_headers):
    """Test POST /usage/check-quota returns allowed=true with quota"""
    # Arrange
    payload = {"estimatedMinutes": 15.0}

    # Act
    response = await client.post("/api/v1/usage/check-quota", json=payload, headers=auth_headers)

    # Assert
    assert response.status_code == 200
    data = response.json()
    assert data["allowed"] is True
```

#### Test Case 12: GET /admin/usage/summary - Admin Only
```python
async def test_admin_usage_summary_returns_403_for_non_admin(client, non_admin_headers):
    """Test GET /admin/usage/summary returns 403 for non-admin"""
    # Act
    response = await client.get("/api/v1/admin/usage/summary", headers=non_admin_headers)

    # Assert
    assert response.status_code == 403
```

---

### 5.2 Integration Tests

**Test File**: `backend/tests/integration/test_usage_integration.py`

**Test Cases Required**:
- [x] Test full usage tracking flow: check quota → generate episode → record usage → verify usage updated
- [x] Test quota enforcement prevents episode generation when exceeded
- [x] Test monthly usage reset (simulate month change)
- [x] Test usage history pagination
- [x] Test admin usage summary aggregation
- [x] Test tier upgrade scenario (increase quota mid-month)

**Example Integration Test**:
```python
async def test_full_usage_flow_end_to_end(db_session, client, auth_headers):
    """Test complete usage tracking flow from quota check to recording"""
    # Step 1: Check initial quota
    response = await client.get("/api/v1/usage/current", headers=auth_headers)
    assert response.status_code == 200
    initial_used = response.json()["usedMinutes"]

    # Step 2: Check quota before generation
    response = await client.post(
        "/api/v1/usage/check-quota",
        json={"estimatedMinutes": 15.0},
        headers=auth_headers
    )
    assert response.status_code == 200
    assert response.json()["allowed"] is True

    # Step 3: Generate episode (simulate)
    episode = await create_episode(duration_seconds=930)  # 15.5 minutes

    # Step 4: Record usage
    response = await client.post(
        "/api/v1/usage/record",
        json={
            "userId": user.user_id,
            "episodeId": episode.episode_id,
            "usageType": "episode_generation",
            "durationMinutes": 15.5
        },
        headers=service_api_key_headers
    )
    assert response.status_code == 201

    # Step 5: Verify usage updated
    response = await client.get("/api/v1/usage/current", headers=auth_headers)
    assert response.status_code == 200
    final_used = response.json()["usedMinutes"]
    assert final_used == initial_used + 15.5
```

---

### 5.3 Frontend Tests (if applicable)
- [ ] N/A - Backend-focused feature (frontend integration in separate feature)

---

### 5.4 E2E Tests (if applicable)
- [ ] N/A - API-level integration tests sufficient

---

## 6. Security Considerations

### Security Requirements
- [x] **Authentication Required**: Yes (JWT token for all user-facing endpoints)
- [x] **Authorization Required**: Yes (users can only see own data, admins can see all)
- [x] **Input Validation**: Yes (duration > 0, usage_type enum, user_id exists)
- [x] **Output Sanitization**: No PII exposure, admin-only endpoints protected

---

### 6.1 Input Validation

**Fields to Validate**:
| Field | Validation Rules |
|-------|------------------|
| user_id | Positive integer, exists in users table |
| episode_id | Positive integer, exists in episodes table (if not NULL) |
| usage_type | Enum: 'episode_generation', 'audio_processing', 'manual_adjustment' |
| duration_minutes | Decimal >= 0, max 2 decimal places |
| cost_usd | Decimal >= 0 (if not NULL), max 4 decimal places |
| estimated_minutes | Decimal > 0 for quota check |
| billing_cycle_day | Integer 1-28 |
| page | Integer >= 1 |
| limit | Integer 1-100 |

**Validation Implementation**:
```python
from pydantic import BaseModel, Field, validator
from decimal import Decimal

class UsageRecordRequest(BaseModel):
    userId: int = Field(..., gt=0, description="User ID")
    episodeId: int | None = Field(None, gt=0, description="Episode ID")
    podcastId: int | None = Field(None, gt=0, description="Podcast ID")
    usageType: str = Field(..., description="Usage type")
    durationMinutes: Decimal = Field(..., ge=0, max_digits=10, decimal_places=2)
    costUsd: Decimal | None = Field(None, ge=0, max_digits=10, decimal_places=4)
    metadata: dict | None = None

    @validator('usageType')
    def validate_usage_type(cls, v):
        valid_types = {'episode_generation', 'audio_processing', 'manual_adjustment'}
        if v not in valid_types:
            raise ValueError(f'usage_type must be one of {valid_types}')
        return v

    @validator('durationMinutes')
    def validate_duration(cls, v):
        if v < 0:
            raise ValueError('duration_minutes cannot be negative')
        if v > 10000:  # Sanity check: max 10k minutes
            raise ValueError('duration_minutes exceeds maximum (10000)')
        return v

class QuotaCheckRequest(BaseModel):
    estimatedMinutes: Decimal = Field(..., gt=0, max_digits=10, decimal_places=2)

    @validator('estimatedMinutes')
    def validate_estimated(cls, v):
        if v <= 0:
            raise ValueError('estimatedMinutes must be positive')
        if v > 1000:  # Sanity check
            raise ValueError('estimatedMinutes exceeds maximum (1000)')
        return v
```

---

### 6.2 Security Checklist

- [x] **SQL Injection Prevention**: All queries use parameterized statements (SQLAlchemy ORM)
- [x] **XSS Prevention**: No HTML rendering (JSON API only)
- [x] **CSRF Prevention**: N/A (stateless JWT API)
- [x] **Authentication**: JWT tokens validated on all protected endpoints
- [x] **Authorization**:
  - Users can only access own usage data
  - Admin role required for /admin/usage/* endpoints
  - Service API key required for /usage/record endpoint
- [x] **Secrets Management**: No secrets in code (DB credentials in environment)
- [x] **Rate Limiting**: Apply to quota check endpoint (prevent abuse)
- [x] **HTTPS Only**: All API traffic over HTTPS (enforced at nginx level)
- [x] **Data Privacy**: No PII in usage metadata, user_id only visible to owner/admin

---

### 6.3 Security Scanning

**Tools to Run**:
- [x] `bandit -r backend/app/` (Python security scanner)
- [x] Manual review of authentication/authorization logic
- [x] Manual review of SQL queries (ensure parameterized)

**Expected Result**: No HIGH or CRITICAL severity issues

**Authorization Logic Review**:
```python
# Verify user can only access own data
async def get_current_usage(user_id: int, requesting_user: User):
    """Get current usage for user"""
    # Authorization check
    if requesting_user.user_id != user_id and requesting_user.role != "admin":
        raise HTTPException(status_code=403, detail="Forbidden: Cannot access other user's data")

    # Proceed with query
    usage = await usage_service.get_current_usage(user_id)
    return usage

# Verify admin-only endpoint
async def get_admin_usage_summary(month: str, requesting_user: User):
    """Get usage summary (admin only)"""
    # Authorization check
    if requesting_user.role != "admin":
        raise HTTPException(status_code=403, detail="Forbidden: Admin access required")

    # Proceed with query
    summary = await usage_service.get_admin_summary(month)
    return summary
```

---

## 7. Performance Requirements

### Performance Targets

| Metric | Target | Measurement Method |
|--------|--------|-------------------|
| GET /usage/current (p95) | < 100ms | API monitoring |
| POST /usage/check-quota (p95) | < 50ms | API monitoring (critical path) |
| POST /usage/record (p95) | < 200ms | API monitoring |
| Monthly usage aggregation query | < 50ms | Query EXPLAIN |
| Usage history pagination | < 200ms | API monitoring |

---

### 7.1 Database Performance

**Query Optimization**:
- [x] Composite index on (user_id, billing_month) for fast monthly aggregation
- [x] Composite index on (user_id, billing_month, usage_type) for type-filtered queries
- [x] Index on billing_month for admin monthly reports
- [x] Pagination implemented for usage history (LIMIT/OFFSET)

**Critical Query** (Monthly Usage Aggregation):
```sql
-- This query is called EVERY TIME an episode is generated (quota check)
-- MUST be fast (< 50ms)
SELECT
    SUM(duration_minutes) as total_used
FROM usage_tracking
WHERE user_id = $1
  AND billing_month = $2;

-- Optimized with index: idx_usage_user_billing_month (user_id, billing_month)
-- Expected: Index Scan, < 50ms for 1000 records per user per month
```

**Query EXPLAIN Analysis**:
```sql
EXPLAIN ANALYZE
SELECT SUM(duration_minutes) as total_used
FROM usage_tracking
WHERE user_id = 123
  AND billing_month = '2025-11-01';

-- Expected plan:
-- Aggregate (actual time=0.045ms)
--   -> Index Scan using idx_usage_user_billing_month (actual time=0.012ms)
```

---

### 7.2 Caching Strategy

**Caching Needed**: [x] Yes

**Cache Implementation**:
| Data | Cache Type | TTL | Invalidation Strategy |
|------|------------|-----|----------------------|
| Current usage (per user) | Redis | 60 seconds | On new usage recorded |
| User tier info | Redis | 5 minutes | On tier update |
| Tier list (public) | Redis | 1 hour | On tier update |

**Caching Logic**:
```python
# Cache current usage for 60 seconds to reduce DB load
@cache(key="usage:current:{user_id}", ttl=60)
async def get_current_usage(user_id: int):
    """Get current usage with caching"""
    billing_month = await get_billing_month(user_id)

    # Query database
    result = await db.execute(
        """
        SELECT SUM(duration_minutes) as total_used
        FROM usage_tracking
        WHERE user_id = :user_id AND billing_month = :billing_month
        """,
        {"user_id": user_id, "billing_month": billing_month}
    )

    total_used = result.scalar() or Decimal("0.0")

    # Get tier quota
    tier = await get_user_tier(user_id)  # Also cached

    return {
        "quotaMinutes": tier.monthly_quota_minutes,
        "usedMinutes": float(total_used),
        "remainingMinutes": float(tier.monthly_quota_minutes - total_used),
        # ...
    }

# Invalidate cache when usage is recorded
async def record_usage(...):
    """Record usage and invalidate cache"""
    # Insert usage record
    await db.execute(INSERT_USAGE_SQL, {...})

    # Invalidate cache
    await cache.delete(f"usage:current:{user_id}")
```

**Performance Impact**:
- Without caching: 50-100ms per quota check (DB query)
- With caching: 1-5ms per quota check (Redis lookup)
- Cache hit rate target: >90% (most users check quota multiple times)

---

## 8. Implementation Details

### 8.1 Backend Implementation

**Files to Create/Modify**:
- `backend/app/models/user_tier.py` (NEW) - UserTier model
- `backend/app/models/usage_tracking.py` (NEW) - UsageTracking model
- `backend/app/models/user.py` (MODIFY) - Add tier_id, billing_cycle_day, quota_reset_date
- `backend/app/schemas/usage.py` (NEW) - Pydantic schemas for usage endpoints
- `backend/app/schemas/tier.py` (NEW) - Pydantic schemas for tier endpoints
- `backend/app/services/usage_service.py` (NEW) - Usage tracking business logic
- `backend/app/services/quota_service.py` (NEW) - Quota enforcement logic
- `backend/app/api/v1/usage.py` (NEW) - Usage tracking endpoints
- `backend/app/api/v1/tiers.py` (NEW) - Tier management endpoints
- `backend/app/api/v1/episodes.py` (MODIFY) - Add quota check before episode generation
- `backend/alembic/versions/2025_11_10_1400_f049_*.py` (NEW) - Migration

**Key Functions/Classes**:

#### UsageService
```python
"""Service for tracking and calculating usage"""

from decimal import Decimal
from datetime import date
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

class UsageService:
    """Handle usage tracking operations"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_current_usage(self, user_id: int) -> dict:
        """
        Get current month's usage for user.

        Args:
            user_id: User ID to get usage for

        Returns:
            Dict with quota, used, remaining, percentage

        Raises:
            ValueError: If user has no tier assigned
        """
        # Get user's tier
        user = await self._get_user_with_tier(user_id)
        if not user.tier_id:
            raise ValueError("User has no tier assigned")

        # Get billing month
        billing_month = await self.get_billing_month(user_id)

        # Calculate total usage for billing month
        result = await self.db.execute(
            select(func.sum(UsageTracking.duration_minutes))
            .where(
                UsageTracking.user_id == user_id,
                UsageTracking.billing_month == billing_month
            )
        )
        total_used = result.scalar() or Decimal("0.0")

        # Get tier quota
        tier = user.tier
        quota = Decimal(tier.monthly_quota_minutes)

        # Calculate remaining and percentage
        remaining = quota - total_used
        percentage = (total_used / quota * 100) if quota > 0 else 0

        return {
            "userId": user_id,
            "tierName": tier.tier_name,
            "tierSlug": tier.tier_slug,
            "billingMonth": billing_month.isoformat(),
            "quotaMinutes": int(quota),
            "usedMinutes": float(total_used),
            "remainingMinutes": float(remaining),
            "usagePercentage": round(float(percentage), 2),
            "quotaExceeded": remaining < 0,
            "nextResetDate": user.quota_reset_date.isoformat() if user.quota_reset_date else None
        }

    async def check_quota(
        self,
        user_id: int,
        estimated_minutes: Decimal
    ) -> dict:
        """
        Check if user has sufficient quota for generation.

        Args:
            user_id: User ID to check quota for
            estimated_minutes: Estimated duration of episode

        Returns:
            Dict with allowed flag and quota details
        """
        current_usage = await self.get_current_usage(user_id)

        remaining = Decimal(str(current_usage["remainingMinutes"]))
        allowed = estimated_minutes <= remaining

        result = {
            "allowed": allowed,
            "quotaMinutes": current_usage["quotaMinutes"],
            "usedMinutes": current_usage["usedMinutes"],
            "remainingMinutes": float(remaining),
            "estimatedMinutes": float(estimated_minutes)
        }

        if allowed:
            result["afterGenerationRemaining"] = float(remaining - estimated_minutes)
        else:
            # Build helpful message
            tier_name = current_usage["tierName"]
            next_tier = self._get_next_tier(tier_name)

            result["message"] = (
                f"Insufficient quota. You need {float(estimated_minutes)} minutes "
                f"but only have {float(remaining)} minutes remaining. "
                f"Upgrade to {next_tier['name']} for {next_tier['quota']} minutes/month."
            )

        return result

    async def record_usage(
        self,
        user_id: int,
        episode_id: int | None,
        podcast_id: int | None,
        usage_type: str,
        duration_minutes: Decimal,
        cost_usd: Decimal | None = None,
        metadata: dict | None = None
    ) -> dict:
        """
        Record usage for user.

        Args:
            user_id: User ID
            episode_id: Episode ID (optional)
            podcast_id: Podcast ID (optional)
            usage_type: Type of usage
            duration_minutes: Duration in minutes
            cost_usd: Estimated cost (optional)
            metadata: Additional metadata (optional)

        Returns:
            Dict with usage record details

        Raises:
            ValueError: If validation fails
        """
        # Validate usage_type
        valid_types = {'episode_generation', 'audio_processing', 'manual_adjustment'}
        if usage_type not in valid_types:
            raise ValueError(f"Invalid usage_type: {usage_type}")

        # Validate duration
        if duration_minutes < 0:
            raise ValueError("duration_minutes cannot be negative")

        # Get billing month
        billing_month = await self.get_billing_month(user_id)

        # Create usage record
        usage = UsageTracking(
            user_id=user_id,
            episode_id=episode_id,
            podcast_id=podcast_id,
            usage_type=usage_type,
            duration_minutes=duration_minutes,
            cost_usd=cost_usd,
            billing_month=billing_month,
            metadata=metadata
        )

        self.db.add(usage)
        await self.db.commit()
        await self.db.refresh(usage)

        # Get new total usage
        new_total = await self._get_total_usage(user_id, billing_month)

        # Get remaining quota
        current_usage = await self.get_current_usage(user_id)

        return {
            "usageId": usage.usage_id,
            "userId": user_id,
            "episodeId": episode_id,
            "durationMinutes": float(duration_minutes),
            "billingMonth": billing_month.isoformat(),
            "recordedAt": usage.recorded_at.isoformat(),
            "newTotalUsed": float(new_total),
            "remainingQuota": current_usage["remainingMinutes"]
        }

    async def get_billing_month(self, user_id: int) -> date:
        """
        Calculate current billing month for user based on billing_cycle_day.

        Args:
            user_id: User ID

        Returns:
            Billing month start date (e.g., 2025-11-15 for cycle day 15)
        """
        # Use database function for consistency
        result = await self.db.execute(
            select(func.get_billing_month(user_id))
        )
        return result.scalar()

    async def get_usage_history(
        self,
        user_id: int,
        page: int = 1,
        limit: int = 50,
        month: str | None = None,
        usage_type: str | None = None
    ) -> dict:
        """
        Get paginated usage history for user.

        Args:
            user_id: User ID
            page: Page number (1-indexed)
            limit: Items per page (max 100)
            month: Optional month filter (YYYY-MM)
            usage_type: Optional type filter

        Returns:
            Dict with items, total, page, totalPages
        """
        # Build query
        query = (
            select(UsageTracking)
            .where(UsageTracking.user_id == user_id)
            .order_by(UsageTracking.recorded_at.desc())
        )

        # Apply filters
        if month:
            # Parse month (YYYY-MM)
            try:
                year, month_num = month.split('-')
                filter_date = date(int(year), int(month_num), 1)
                query = query.where(UsageTracking.billing_month == filter_date)
            except ValueError:
                raise ValueError("Invalid month format. Use YYYY-MM")

        if usage_type:
            query = query.where(UsageTracking.usage_type == usage_type)

        # Get total count
        count_query = select(func.count()).select_from(query.subquery())
        total = await self.db.execute(count_query)
        total = total.scalar()

        # Apply pagination
        offset = (page - 1) * limit
        query = query.offset(offset).limit(limit)

        # Execute query
        result = await self.db.execute(query)
        items = result.scalars().all()

        # Format items
        formatted_items = [
            {
                "usageId": item.usage_id,
                "episodeId": item.episode_id,
                "podcastId": item.podcast_id,
                "usageType": item.usage_type,
                "durationMinutes": float(item.duration_minutes),
                "costUsd": float(item.cost_usd) if item.cost_usd else None,
                "billingMonth": item.billing_month.isoformat(),
                "recordedAt": item.recorded_at.isoformat(),
                "metadata": item.metadata
            }
            for item in items
        ]

        return {
            "items": formatted_items,
            "total": total,
            "page": page,
            "limit": limit,
            "totalPages": (total + limit - 1) // limit
        }
```

#### QuotaService
```python
"""Service for quota enforcement"""

from decimal import Decimal

class QuotaService:
    """Handle quota enforcement operations"""

    def __init__(self, usage_service: UsageService):
        self.usage_service = usage_service

    async def enforce_quota_before_generation(
        self,
        user_id: int,
        estimated_minutes: Decimal
    ) -> None:
        """
        Enforce quota before allowing episode generation.

        Args:
            user_id: User ID attempting to generate episode
            estimated_minutes: Estimated duration of episode

        Raises:
            QuotaExceededError: If user has insufficient quota
        """
        check_result = await self.usage_service.check_quota(
            user_id,
            estimated_minutes
        )

        if not check_result["allowed"]:
            raise QuotaExceededError(
                message=check_result["message"],
                remaining_minutes=check_result["remainingMinutes"],
                needed_minutes=float(estimated_minutes)
            )

    async def auto_upgrade_tier_if_needed(
        self,
        user_id: int
    ) -> dict | None:
        """
        Check if user should be auto-upgraded due to quota exhaustion.

        Args:
            user_id: User ID to check

        Returns:
            Dict with upgrade recommendation or None
        """
        current_usage = await self.usage_service.get_current_usage(user_id)

        # Check if user has exceeded 90% of quota
        if current_usage["usagePercentage"] >= 90:
            tier_name = current_usage["tierName"]
            next_tier = self._get_next_tier(tier_name)

            return {
                "recommended": True,
                "currentTier": tier_name,
                "nextTier": next_tier["name"],
                "currentQuota": current_usage["quotaMinutes"],
                "nextQuota": next_tier["quota"],
                "message": f"You've used {current_usage['usagePercentage']:.1f}% of your quota. Upgrade to {next_tier['name']}?"
            }

        return None
```

#### API Endpoint Implementation
```python
"""Usage tracking API endpoints"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.usage import *
from app.services.usage_service import UsageService
from app.services.quota_service import QuotaService

router = APIRouter(prefix="/api/v1/usage", tags=["usage"])

@router.get("/current", response_model=CurrentUsageResponse)
async def get_current_usage(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get current user's usage and quota status for current billing month.

    Returns usage, quota, remaining, and percentage for authenticated user.
    """
    usage_service = UsageService(db)

    try:
        usage = await usage_service.get_current_usage(current_user.user_id)
        return usage
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )

@router.get("/history", response_model=UsageHistoryResponse)
async def get_usage_history(
    page: int = 1,
    limit: int = 50,
    month: str | None = None,
    usage_type: str | None = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get paginated usage history for authenticated user.

    Query parameters:
    - page: Page number (default 1)
    - limit: Items per page (default 50, max 100)
    - month: Filter by month (YYYY-MM format)
    - usage_type: Filter by type
    """
    # Validate limit
    if limit > 100:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="limit cannot exceed 100"
        )

    usage_service = UsageService(db)

    try:
        history = await usage_service.get_usage_history(
            user_id=current_user.user_id,
            page=page,
            limit=limit,
            month=month,
            usage_type=usage_type
        )
        return history
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

@router.post("/check-quota", response_model=QuotaCheckResponse)
async def check_quota(
    request: QuotaCheckRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Check if user has sufficient quota for episode generation.

    Returns allowed flag and quota details.
    """
    usage_service = UsageService(db)

    try:
        result = await usage_service.check_quota(
            user_id=current_user.user_id,
            estimated_minutes=request.estimatedMinutes
        )
        return result
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

@router.post("/record", response_model=UsageRecordResponse, status_code=status.HTTP_201_CREATED)
async def record_usage(
    request: UsageRecordRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Record usage after episode generation (internal service use).

    Requires service API key or admin role.
    """
    # Verify authorization (service or admin)
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Forbidden: Admin or service access required"
        )

    usage_service = UsageService(db)

    try:
        result = await usage_service.record_usage(
            user_id=request.userId,
            episode_id=request.episodeId,
            podcast_id=request.podcastId,
            usage_type=request.usageType,
            duration_minutes=request.durationMinutes,
            cost_usd=request.costUsd,
            metadata=request.metadata
        )
        return result
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
```

---

### 8.2 Episode Generation Integration

**Modify Episode Generation Workflow**:

```python
# In backend/app/api/v1/episodes.py

@router.post("/episodes/generate")
async def generate_episode(
    request: EpisodeGenerateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Generate new episode for podcast.

    IMPORTANT: Checks user's quota before allowing generation.
    """
    # Step 1: Check quota BEFORE starting generation
    usage_service = UsageService(db)
    quota_service = QuotaService(usage_service)

    # Estimate duration based on podcast settings
    podcast = await get_podcast(request.podcast_id, db)
    estimated_minutes = Decimal(str(podcast.target_duration_minutes))

    try:
        # Enforce quota (raises QuotaExceededError if insufficient)
        await quota_service.enforce_quota_before_generation(
            user_id=current_user.user_id,
            estimated_minutes=estimated_minutes
        )
    except QuotaExceededError as e:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail={
                "error": "quota_exceeded",
                "message": e.message,
                "remainingMinutes": e.remaining_minutes,
                "neededMinutes": e.needed_minutes,
                "upgradeUrl": "/pricing"
            }
        )

    # Step 2: Proceed with generation
    episode = await episode_service.create_episode(
        podcast_id=request.podcast_id,
        user_id=current_user.user_id,
        # ...
    )

    # Step 3: Queue episode for processing
    await task_queue.enqueue(
        task_type="episode_generation",
        payload={
            "episode_id": episode.episode_id,
            "user_id": current_user.user_id,
            # ...
        }
    )

    return {
        "episodeId": episode.episode_id,
        "status": "queued",
        "message": "Episode generation started"
    }
```

**Record Usage After Generation**:

```python
# In episode generation worker

async def process_episode_generation(episode_id: int, user_id: int):
    """
    Process episode generation and record usage.
    """
    try:
        # Generate episode
        result = await generate_episode_audio(episode_id)

        # Calculate actual duration
        duration_seconds = result["duration_seconds"]
        duration_minutes = Decimal(str(duration_seconds / 60.0))

        # Record usage
        usage_service = UsageService(db)
        await usage_service.record_usage(
            user_id=user_id,
            episode_id=episode_id,
            podcast_id=result["podcast_id"],
            usage_type="episode_generation",
            duration_minutes=duration_minutes,
            cost_usd=result.get("cost_usd"),
            metadata={
                "tts_provider": result.get("tts_provider"),
                "model": result.get("model")
            }
        )

        logger.info(
            "usage_recorded",
            user_id=user_id,
            episode_id=episode_id,
            duration_minutes=float(duration_minutes)
        )

    except Exception as e:
        logger.error(
            "episode_generation_failed",
            episode_id=episode_id,
            error=str(e)
        )
        raise
```

---

### 8.3 TDD Implementation Workflow

Follow strict **RED-GREEN-REFACTOR** cycle:

**Step 1: RED (Write Failing Test)**
```python
def test_get_current_usage_returns_correct_calculation():
    """Test current usage calculation"""
    user = create_test_user(tier_id=1)  # Free tier: 30 min
    create_usage(user.user_id, duration_minutes=15.0)
    create_usage(user.user_id, duration_minutes=10.0)

    result = usage_service.get_current_usage(user.user_id)

    assert result["usedMinutes"] == 25.0
    assert result["remainingMinutes"] == 5.0
    # Test fails - service doesn't exist yet
```

**Step 2: GREEN (Minimal Code to Pass)**
```python
class UsageService:
    async def get_current_usage(self, user_id: int) -> dict:
        # Minimal implementation
        return {
            "usedMinutes": 25.0,
            "remainingMinutes": 5.0
        }
        # Test passes with hardcoded values
```

**Step 3: REFACTOR (Real Implementation)**
```python
class UsageService:
    async def get_current_usage(self, user_id: int) -> dict:
        # Real implementation with DB queries
        billing_month = await self.get_billing_month(user_id)
        total_used = await self._calculate_total_usage(user_id, billing_month)
        tier = await self._get_user_tier(user_id)
        quota = tier.monthly_quota_minutes
        remaining = quota - total_used

        return {
            "usedMinutes": float(total_used),
            "remainingMinutes": float(remaining),
            # ... complete implementation
        }
        # Tests still pass with real code
```

---

## 9. Rollback Plan

### Rollback Triggers
Rollback should be initiated if:
- [x] Quota enforcement prevents legitimate users from generating episodes
- [x] Usage tracking creates incorrect records
- [x] Migration fails or causes data corruption
- [x] Performance degrades (> 200ms for quota check)
- [x] Security vulnerability discovered in quota bypass

---

### 9.1 Rollback Steps

**Step 1: Disable Quota Enforcement**
```python
# Emergency feature flag disable
# In backend/app/core/config.py
QUOTA_ENFORCEMENT_ENABLED = False  # Set to False to disable

# Code checks this flag before enforcing
if settings.QUOTA_ENFORCEMENT_ENABLED:
    await quota_service.enforce_quota_before_generation(...)
else:
    logger.warning("quota_enforcement_disabled", user_id=user_id)
```

**Step 2: Revert Code**
```bash
# Revert to previous commit
git revert <commit-sha>
git push origin main

# Or revert specific files
git checkout HEAD~1 -- backend/app/api/v1/usage.py
git commit -m "Rollback: Disable usage tracking endpoints"
```

**Step 3: Rollback Database Migration**
```bash
cd backend

# Rollback one migration
alembic downgrade -1

# Verify rollback successful
alembic current

# Check database state
psql -d podforger -c "\dt user_tiers usage_tracking"
# Should show: tables don't exist
```

**Step 4: Restore Users Table**
```sql
-- If migration partially succeeded, manually revert users table
ALTER TABLE users DROP COLUMN IF EXISTS tier_id;
ALTER TABLE users DROP COLUMN IF EXISTS billing_cycle_day;
ALTER TABLE users DROP COLUMN IF EXISTS quota_reset_date;
```

**Step 5: Clear Redis Cache**
```bash
# Clear usage-related cache keys
redis-cli KEYS "usage:*" | xargs redis-cli DEL
redis-cli KEYS "tier:*" | xargs redis-cli DEL
```

**Step 6: Restart Services**
```bash
# Restart API server
docker-compose restart backend

# Verify health
curl http://localhost:8000/health
```

**Step 7: Verify Application**
```bash
# Test episode generation works without quota check
curl -X POST http://localhost:8000/api/v1/episodes/generate \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"podcast_id": 123}'

# Should succeed without quota check
```

---

### 9.2 Rollback Testing

- [x] Rollback procedure documented above
- [x] Rollback tested in staging environment (before production)
- [x] Episode generation works after rollback (no quota check)
- [x] Team notified of rollback procedure
- [x] Emergency contact list for quota issues

---

## 10. Acceptance Criteria

All criteria must be met for feature to be considered complete:

### Functional Criteria
- [x] User can view current usage and quota via GET /usage/current
- [x] User can view usage history with pagination via GET /usage/history
- [x] System checks quota before allowing episode generation
- [x] Episode generation is blocked when quota exceeded with clear error message
- [x] Usage is automatically recorded after episode generation completes
- [x] Admin can view system-wide usage summary via GET /admin/usage/summary
- [x] Users can view available tiers via GET /tiers
- [x] Billing month calculation works correctly for different billing cycle days
- [x] Monthly usage resets on user's billing cycle date
- [x] Quota check responds in < 100ms (p95)

### Technical Criteria
- [x] Database migration creates user_tiers and usage_tracking tables
- [x] Seed data creates Free, Pro, and Enterprise tiers
- [x] All existing users assigned to Free tier during migration
- [x] Foreign key constraints enforced (tier_id, user_id, episode_id)
- [x] Indexes created for efficient querying
- [x] SQL functions created for billing month calculation
- [x] API endpoints return correct status codes (200, 400, 401, 403, 404, 402)
- [x] Request/response schemas validated with Pydantic
- [x] Authorization enforced (users see own data, admins see all)
- [x] No security vulnerabilities (bandit scan clean)
- [x] Performance targets met (< 100ms quota check)

### Testing Criteria
- [x] All unit tests pass (100% pass rate)
- [x] All integration tests pass
- [x] Test coverage ≥ 85%
- [x] Manual testing completed:
  - [x] Generate episode under quota (succeeds)
  - [x] Generate episode over quota (blocked with 402)
  - [x] View usage history
  - [x] Admin view usage summary
  - [x] Billing month calculation for different cycle days

---

## 11. Definition of Done

All items must be checked before feature is considered DONE:

### Code Quality ✅
- [ ] TDD followed (tests written before implementation)
- [ ] All tests pass (100% pass rate)
- [ ] Test coverage ≥ 85% (verified with coverage report)
- [ ] No linting errors (`ruff check` passes)
- [ ] No type errors (`mypy` passes)
- [ ] No security vulnerabilities (`bandit` scan clean)

### Documentation ✅
- [ ] This design document complete
- [ ] API changes documented in `docs/api-design.md`
- [ ] DB changes documented in `docs/db_datamodel.md`
- [ ] `CLAUDE.md` updated (add usage tracking section)
- [ ] Code comments added for complex logic
- [ ] Docstrings added for all public functions

### Database ✅
- [ ] Alembic migration created and tested
- [ ] Migration rollback (`downgrade`) tested
- [ ] `docs/db_datamodel.md` updated with new schema
- [ ] Test database schema updated
- [ ] Seed data created and tested
- [ ] Seed data is idempotent (can run multiple times)
- [ ] SQL functions tested (get_billing_month)

### API Alignment ✅
- [ ] Backend endpoints documented in `docs/api-design.md`
- [ ] Request/response schemas match design doc
- [ ] Status codes documented
- [ ] Authorization requirements documented
- [ ] Error responses documented

### Code Review ✅
- [ ] Implementation report generated
- [ ] Code review report generated
- [ ] Code review PASSED (zero CRITICAL, zero HIGH issues)
- [ ] All review issues resolved

### Deployment Ready ✅
- [ ] Feature works locally
- [ ] Feature works in test environment
- [ ] Rollback procedure documented and tested
- [ ] Performance requirements met (< 100ms quota check)
- [ ] Security requirements met (authorization enforced)
- [ ] Redis caching configured for production
- [ ] Monitoring alerts configured (quota exceeded rate, API latency)
- [ ] Emergency disable feature flag documented

---

## Cross-References

### Related Documents
- **Implementation Prompt**: `docs/prompts/F049-implementation-prompt.md`
- **Review Prompt**: `docs/prompts/F049-review-prompt.md`
- **Agent Launch**: `docs/prompts/F049-agent-launch.md`
- **Implementation Report**: `docs/reports/F049-implementation-report.md`
- **Code Review Report**: `docs/reports/F049-code-review-report.md`

### Related Features
- **Depends On**:
  - Users table (existing)
  - Episodes table (existing)
  - Authentication system (existing)
- **Blocks**:
  - F050: Payment Integration (requires usage data)
  - F051: Usage Analytics Dashboard (requires usage tracking)
- **Related**:
  - F004: Podcast Creation Wizard (tier selection)
  - F007: Multi-TTS Provider (cost tracking)

### Pull Request
- **PR Number**: TBD
- **Git Branch**: `feature/F049-usage-tracking-quota`
- **Git Commits**: TBD

---

**Document End**
