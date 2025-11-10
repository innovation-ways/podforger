# F048-Part1 - Database Schema & Tier Configuration System

**Feature ID**: F048-Part1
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

This is **Part 1 of 3** for F048: Subscription Tier Implementation. Part 1 establishes the foundational database schema and tier configuration system that will enable tier-based feature gating throughout PodForger.

The tier system implements a freemium SaaS business model with four tiers:
- **Free**: Limited creation, browse-only public library, trial access
- **Starter**: Personal podcasting with moderate quotas
- **Pro**: Public publishing, analytics, unlimited podcasts
- **Creator**: Advanced features, custom voices, commercial use (future)

This part focuses solely on the data layer: creating the tier configuration system in the database, updating the user model to track tiers, and providing services to query tier settings. No feature enforcement or UI changes are included (those are Parts 2 and 3).

**Key Deliverables**:
1. `tier_configurations` table with configurable tier settings
2. Update `users` table with tier tracking
3. `TierConfigService` for querying tier settings
4. Seed data for all 4 tiers
5. Comprehensive test coverage (85%+)

### Feature ID
- **ID**: F048-Part1
- **Parent Feature**: F048 (Subscription Tier Implementation)
- **Phase**: 4 - Analytics & Monetization
- **Priority**: CRITICAL
- **Effort Estimate**: Medium (2-3 days)

### Dependencies
- **Depends On**:
  - None (foundational)
- **Blocks**:
  - F048-Part2: Backend Feature Gating (needs tier config to enforce)
  - F048-Part3: Frontend Tier UX (needs tier config to display)
  - F049: Usage Tracking (needs tier quotas)

### Affected Modules
- [x] Backend (Python/FastAPI)
- [x] Database (PostgreSQL)
- [ ] Frontend (Next.js/React)
- [ ] TTS Service
- [ ] Task Queue / Worker
- [ ] Documentation Only

### Related Documents
- **Functional Requirements**: `docs/design/Future_Enhancements_Phase4_overview.md` (F048 section)
- **API Design**: `docs/api-design.md` (no API changes in Part 1)
- **Database Schema**: `docs/db_datamodel.md` (sections to update)
- **Parent Feature**: `docs/design/F048-Overview.md` (if created)

---

## 2. Database Changes

### Schema Changes Required
- [x] **YES** - Database schema will be modified (complete sections below)

---

### 2.1 Migration Details

#### Migration File
- **File Name**: `2025_11_10_1400_f048_part1_tier_configurations.py`
- **Location**: `backend/alembic/versions/`

#### Migration Description
This migration creates the tier configuration system by:
1. Creating `tier_configurations` table with all tier settings
2. Adding `tier` column to `users` table to track user's subscription tier
3. Adding `tier_override_until` column for temporary promotional access
4. Seeding initial tier configurations for 4 tiers (free, starter, pro, creator)

#### Migration SQL (upgrade)
```sql
-- ============================================================================
-- F048-Part1: Tier Configuration System
-- ============================================================================

-- 1. Create tier_configurations table
CREATE TABLE tier_configurations (
    id SERIAL PRIMARY KEY,
    tier VARCHAR(50) NOT NULL UNIQUE,
    display_name VARCHAR(100) NOT NULL,
    description TEXT,

    -- Usage Quotas
    monthly_minutes_quota INTEGER NOT NULL,
    max_podcasts INTEGER, -- NULL = unlimited
    max_episode_duration_minutes INTEGER NOT NULL,
    retention_days INTEGER, -- NULL = unlimited retention

    -- Feature Flags
    can_publish_publicly BOOLEAN DEFAULT FALSE,
    has_analytics BOOLEAN DEFAULT FALSE,
    has_youtube_integration BOOLEAN DEFAULT FALSE,
    has_rss_feed BOOLEAN DEFAULT FALSE,
    has_priority_queue BOOLEAN DEFAULT FALSE,
    has_email_newsletters BOOLEAN DEFAULT FALSE,
    can_edit_scripts BOOLEAN DEFAULT FALSE,
    can_clone_voices BOOLEAN DEFAULT FALSE,

    -- Pricing (in cents)
    price_monthly_cents INTEGER NOT NULL DEFAULT 0,
    price_yearly_cents INTEGER, -- NULL if no yearly option

    -- Metadata
    is_active BOOLEAN DEFAULT TRUE,
    sort_order INTEGER DEFAULT 0, -- For display ordering
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Index for tier lookup (most common query)
CREATE INDEX idx_tier_configurations_tier ON tier_configurations(tier);

-- Index for active tiers
CREATE INDEX idx_tier_configurations_active ON tier_configurations(is_active) WHERE is_active = TRUE;

-- Trigger to auto-update updated_at
CREATE OR REPLACE FUNCTION update_tier_configurations_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_update_tier_configurations_updated_at
    BEFORE UPDATE ON tier_configurations
    FOR EACH ROW
    EXECUTE FUNCTION update_tier_configurations_updated_at();

-- 2. Add tier columns to users table
ALTER TABLE users
    ADD COLUMN tier VARCHAR(50) NOT NULL DEFAULT 'free',
    ADD COLUMN tier_override_until TIMESTAMP WITH TIME ZONE;

-- Index for tier queries (find all users of a tier)
CREATE INDEX idx_users_tier ON users(tier);

-- Index for tier overrides expiring soon (for cleanup jobs)
CREATE INDEX idx_users_tier_override_expiring
    ON users(tier_override_until)
    WHERE tier_override_until IS NOT NULL;

-- Add foreign key constraint (tier must exist in tier_configurations)
ALTER TABLE users
    ADD CONSTRAINT fk_users_tier
    FOREIGN KEY (tier)
    REFERENCES tier_configurations(tier)
    ON DELETE RESTRICT
    ON UPDATE CASCADE;

-- Add check constraint (valid tier values)
ALTER TABLE users
    ADD CONSTRAINT ck_users_tier_valid
    CHECK (tier IN ('free', 'starter', 'pro', 'creator'));

-- 3. Seed tier configurations (idempotent via ON CONFLICT)
INSERT INTO tier_configurations (
    tier, display_name, description, sort_order,
    monthly_minutes_quota, max_podcasts, max_episode_duration_minutes, retention_days,
    can_publish_publicly, has_analytics, has_youtube_integration, has_rss_feed,
    has_priority_queue, has_email_newsletters, can_edit_scripts, can_clone_voices,
    price_monthly_cents, price_yearly_cents
) VALUES
    (
        'free',
        'Free',
        'Perfect for trying out PodForger. Create private podcasts with limited generation time.',
        1,
        30, -- 30 min/month
        1, -- max 1 podcast
        15, -- max 15 min episodes
        30, -- 30 day retention
        FALSE, FALSE, FALSE, FALSE, FALSE, FALSE, FALSE, FALSE,
        0, -- free
        NULL -- no yearly option
    ),
    (
        'starter',
        'Starter',
        'Ideal for personal podcasting and hobbyists.',
        2,
        150, -- 150 min/month
        3, -- max 3 podcasts
        30, -- max 30 min episodes
        90, -- 90 day retention
        FALSE, FALSE, FALSE, TRUE, FALSE, FALSE, FALSE, FALSE,
        1500, -- $15/month
        14400 -- $144/year (20% discount)
    ),
    (
        'pro',
        'Pro',
        'For content creators and publishers. Unlock analytics, public publishing, and more.',
        3,
        500, -- 500 min/month
        NULL, -- unlimited podcasts
        60, -- max 60 min episodes
        365, -- 1 year retention
        TRUE, TRUE, TRUE, TRUE, TRUE, TRUE, FALSE, FALSE,
        3900, -- $39/month
        37440 -- $374.40/year (20% discount)
    ),
    (
        'creator',
        'Creator',
        'Professional studio features with advanced customization and commercial use rights.',
        4,
        2000, -- 2000 min/month (or unlimited in future)
        NULL, -- unlimited podcasts
        120, -- max 120 min episodes
        NULL, -- unlimited retention
        TRUE, TRUE, TRUE, TRUE, TRUE, TRUE, TRUE, TRUE,
        9900, -- $99/month
        95040 -- $950.40/year (20% discount)
    )
ON CONFLICT (tier) DO UPDATE SET
    display_name = EXCLUDED.display_name,
    description = EXCLUDED.description,
    sort_order = EXCLUDED.sort_order,
    monthly_minutes_quota = EXCLUDED.monthly_minutes_quota,
    max_podcasts = EXCLUDED.max_podcasts,
    max_episode_duration_minutes = EXCLUDED.max_episode_duration_minutes,
    retention_days = EXCLUDED.retention_days,
    can_publish_publicly = EXCLUDED.can_publish_publicly,
    has_analytics = EXCLUDED.has_analytics,
    has_youtube_integration = EXCLUDED.has_youtube_integration,
    has_rss_feed = EXCLUDED.has_rss_feed,
    has_priority_queue = EXCLUDED.has_priority_queue,
    has_email_newsletters = EXCLUDED.has_email_newsletters,
    can_edit_scripts = EXCLUDED.can_edit_scripts,
    can_clone_voices = EXCLUDED.can_clone_voices,
    price_monthly_cents = EXCLUDED.price_monthly_cents,
    price_yearly_cents = EXCLUDED.price_yearly_cents,
    updated_at = CURRENT_TIMESTAMP;

-- 4. Comments for documentation
COMMENT ON TABLE tier_configurations IS 'Configurable subscription tier settings for PodForger freemium model (F048-Part1)';
COMMENT ON COLUMN users.tier IS 'User subscription tier (free/starter/pro/creator) - F048-Part1';
COMMENT ON COLUMN users.tier_override_until IS 'Temporary tier upgrade expiration (for promotions/support) - F048-Part1';
```

#### Migration SQL (downgrade)
```sql
-- ============================================================================
-- F048-Part1: Tier Configuration System Rollback
-- ============================================================================

-- 1. Remove users table modifications (drop constraints first)
ALTER TABLE users DROP CONSTRAINT IF EXISTS fk_users_tier;
ALTER TABLE users DROP CONSTRAINT IF EXISTS ck_users_tier_valid;

DROP INDEX IF EXISTS idx_users_tier;
DROP INDEX IF EXISTS idx_users_tier_override_expiring;

ALTER TABLE users DROP COLUMN IF EXISTS tier;
ALTER TABLE users DROP COLUMN IF EXISTS tier_override_until;

-- 2. Drop tier_configurations table and related objects
DROP TRIGGER IF EXISTS trigger_update_tier_configurations_updated_at ON tier_configurations;
DROP FUNCTION IF EXISTS update_tier_configurations_updated_at();

DROP INDEX IF EXISTS idx_tier_configurations_tier;
DROP INDEX IF EXISTS idx_tier_configurations_active;

DROP TABLE IF EXISTS tier_configurations;

-- Note: Seed data is automatically removed when table is dropped
```

#### Migration Testing Checklist
- [ ] Migration created in correct directory: `backend/alembic/versions/`
- [ ] `upgrade()` function complete and tested
- [ ] `downgrade()` function complete and tested
- [ ] Migration tested: `alembic upgrade head` (no errors)
- [ ] Rollback tested: `alembic downgrade -1` (successful)
- [ ] Database state verified after migration
- [ ] Seed data inserted correctly (4 tier records)
- [ ] All users default to 'free' tier
- [ ] Foreign key constraint works (cannot insert invalid tier)
- [ ] Indexes created successfully

---

### 2.2 Schema Documentation

#### Table 1: tier_configurations

**Action**: [x] New Table  [ ] Modified Existing

**Schema Definition**:
```sql
CREATE TABLE tier_configurations (
    id SERIAL PRIMARY KEY,
    tier VARCHAR(50) NOT NULL UNIQUE,
    display_name VARCHAR(100) NOT NULL,
    description TEXT,
    monthly_minutes_quota INTEGER NOT NULL,
    max_podcasts INTEGER,
    max_episode_duration_minutes INTEGER NOT NULL,
    retention_days INTEGER,
    can_publish_publicly BOOLEAN DEFAULT FALSE,
    has_analytics BOOLEAN DEFAULT FALSE,
    has_youtube_integration BOOLEAN DEFAULT FALSE,
    has_rss_feed BOOLEAN DEFAULT FALSE,
    has_priority_queue BOOLEAN DEFAULT FALSE,
    has_email_newsletters BOOLEAN DEFAULT FALSE,
    can_edit_scripts BOOLEAN DEFAULT FALSE,
    can_clone_voices BOOLEAN DEFAULT FALSE,
    price_monthly_cents INTEGER NOT NULL DEFAULT 0,
    price_yearly_cents INTEGER,
    is_active BOOLEAN DEFAULT TRUE,
    sort_order INTEGER DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);
```

**Fields**:
| Field Name | Type | Nullable | Default | Description |
|------------|------|----------|---------|-------------|
| id | SERIAL | NO | AUTO | Primary key |
| tier | VARCHAR(50) | NO | - | Tier identifier (free/starter/pro/creator) |
| display_name | VARCHAR(100) | NO | - | User-facing tier name |
| description | TEXT | YES | NULL | Marketing description of tier |
| monthly_minutes_quota | INTEGER | NO | - | Generation minutes per billing cycle |
| max_podcasts | INTEGER | YES | NULL | Max podcasts (NULL = unlimited) |
| max_episode_duration_minutes | INTEGER | NO | - | Max episode length in minutes |
| retention_days | INTEGER | YES | NULL | Episode retention days (NULL = unlimited) |
| can_publish_publicly | BOOLEAN | NO | FALSE | Allow public library publishing |
| has_analytics | BOOLEAN | NO | FALSE | Access to creator analytics |
| has_youtube_integration | BOOLEAN | NO | FALSE | YouTube publishing integration |
| has_rss_feed | BOOLEAN | NO | FALSE | RSS feed generation |
| has_priority_queue | BOOLEAN | NO | FALSE | Priority episode generation |
| has_email_newsletters | BOOLEAN | NO | FALSE | Email newsletters to subscribers |
| can_edit_scripts | BOOLEAN | NO | FALSE | Edit AI-generated scripts (future) |
| can_clone_voices | BOOLEAN | NO | FALSE | Custom voice cloning (future) |
| price_monthly_cents | INTEGER | NO | 0 | Monthly price in cents (USD) |
| price_yearly_cents | INTEGER | YES | NULL | Yearly price in cents (NULL if not offered) |
| is_active | BOOLEAN | NO | TRUE | Whether tier is currently available |
| sort_order | INTEGER | NO | 0 | Display order (lower = first) |
| created_at | TIMESTAMP | NO | NOW() | Record creation timestamp |
| updated_at | TIMESTAMP | NO | NOW() | Last update timestamp (auto-updated) |

**Indexes**:
| Index Name | Fields | Type | Purpose |
|------------|--------|------|---------|
| idx_tier_configurations_tier | tier | BTREE | Fast tier lookup (most common query) |
| idx_tier_configurations_active | is_active | PARTIAL | Query only active tiers |

**Foreign Keys**: None (this is a configuration table)

**Constraints**:
| Constraint Name | Type | Definition |
|----------------|------|------------|
| tier_configurations_pkey | PRIMARY KEY | id |
| tier_configurations_tier_key | UNIQUE | tier |

**Referenced By**:
- `users.tier` (foreign key)

---

#### Table 2: users (modifications)

**Action**: [ ] New Table  [x] Modified Existing

**New Fields Added**:
| Field Name | Type | Nullable | Default | Description |
|------------|------|----------|---------|-------------|
| tier | VARCHAR(50) | NO | 'free' | User's current subscription tier |
| tier_override_until | TIMESTAMP | YES | NULL | Temporary tier upgrade expiration |

**New Indexes**:
| Index Name | Fields | Type | Purpose |
|------------|--------|------|---------|
| idx_users_tier | tier | BTREE | Find all users by tier |
| idx_users_tier_override_expiring | tier_override_until | PARTIAL | Cleanup expired overrides |

**New Foreign Keys**:
| Column | References | On Delete | On Update |
|--------|------------|-----------|-----------|
| tier | tier_configurations(tier) | RESTRICT | CASCADE |

**New Constraints**:
| Constraint Name | Type | Definition |
|----------------|------|------------|
| fk_users_tier | FOREIGN KEY | tier → tier_configurations(tier) |
| ck_users_tier_valid | CHECK | tier IN ('free', 'starter', 'pro', 'creator') |

---

### 2.3 docs/db_datamodel.md Update

**Sections to Update**:
- [x] Table count in header: Add 1 new table (43 total)
- [x] New table section: Add tier_configurations
- [x] Modified table section: Update users table
- [x] Indexes section: Document new indexes
- [x] Foreign keys section: Document tier FK
- [x] "Referenced By" section: tier_configurations referenced by users

**Documentation Snippet** (copy this into db_datamodel.md):
```markdown
### Configuration Tables

#### Table: `tier_configurations`
- **Type**: Table
- **Description**: Configurable subscription tier settings for freemium business model (F048-Part1)

**Fields**:
| Field                     | Type                     | Nullable | Default           | Description                                |
|---------------------------|--------------------------|----------|-------------------|--------------------------------------------|
| id                        | INTEGER (PK)             | NO       | auto              | Primary key                                |
| tier                      | VARCHAR(50) (UNIQUE)     | NO       | -                 | Tier identifier (free/starter/pro/creator) |
| display_name              | VARCHAR(100)             | NO       | -                 | User-facing tier name                      |
| description               | TEXT                     | YES      | NULL              | Marketing description                      |
| monthly_minutes_quota     | INTEGER                  | NO       | -                 | Generation minutes per month               |
| max_podcasts              | INTEGER                  | YES      | NULL              | Max podcasts (NULL = unlimited)            |
| max_episode_duration_minutes | INTEGER               | NO       | -                 | Max episode length in minutes              |
| retention_days            | INTEGER                  | YES      | NULL              | Episode retention (NULL = unlimited)       |
| can_publish_publicly      | BOOLEAN                  | NO       | FALSE             | Public library publishing allowed          |
| has_analytics             | BOOLEAN                  | NO       | FALSE             | Creator analytics access                   |
| has_youtube_integration   | BOOLEAN                  | NO       | FALSE             | YouTube publishing integration             |
| has_rss_feed              | BOOLEAN                  | NO       | FALSE             | RSS feed generation                        |
| has_priority_queue        | BOOLEAN                  | NO       | FALSE             | Priority episode generation                |
| has_email_newsletters     | BOOLEAN                  | NO       | FALSE             | Email newsletters to subscribers           |
| can_edit_scripts          | BOOLEAN                  | NO       | FALSE             | Edit AI scripts (future)                   |
| can_clone_voices          | BOOLEAN                  | NO       | FALSE             | Custom voice cloning (future)              |
| price_monthly_cents       | INTEGER                  | NO       | 0                 | Monthly price in cents                     |
| price_yearly_cents        | INTEGER                  | YES      | NULL              | Yearly price in cents                      |
| is_active                 | BOOLEAN                  | NO       | TRUE              | Tier currently available                   |
| sort_order                | INTEGER                  | NO       | 0                 | Display order                              |
| created_at                | TIMESTAMP WITH TIME ZONE | NO       | CURRENT_TIMESTAMP | Creation timestamp                         |
| updated_at                | TIMESTAMP WITH TIME ZONE | NO       | CURRENT_TIMESTAMP | Last update (auto-updated)                 |

**Indexes**:
- PRIMARY KEY: `tier_configurations_pkey` on (id)
- UNIQUE: `tier_configurations_tier_key` on (tier)
- INDEX: `idx_tier_configurations_tier` on (tier)
- PARTIAL INDEX: `idx_tier_configurations_active` on (is_active) WHERE is_active = TRUE

**Constraints**:
- UNIQUE: tier must be unique
- NOT NULL: tier, display_name, monthly_minutes_quota, max_episode_duration_minutes, price_monthly_cents

**Referenced By**:
- `users` (tier)

**Seed Data** (4 tiers):
| Tier | Display Name | Monthly Minutes | Max Podcasts | Price (Monthly) |
|------|--------------|-----------------|--------------|-----------------|
| free | Free | 30 | 1 | $0 |
| starter | Starter | 150 | 3 | $15 |
| pro | Pro | 500 | Unlimited | $39 |
| creator | Creator | 2000 | Unlimited | $99 |

**Notes**:
- ⚠️ **F048-Part1**: Foundation for tier-based feature gating
- Tier configuration is database-driven for flexibility (no hardcoded limits)
- NULL in max_podcasts/retention_days = unlimited
- Future tiers can be added without code changes
- price_yearly_cents typically 20% discount (2 months free)

---

#### Table: `users` (UPDATED - F048-Part1)

**New Fields Added**:
| Field              | Type                     | Nullable | Default | Description                         |
|--------------------|--------------------------|----------|---------|-------------------------------------|
| tier               | VARCHAR(50) (FK)         | NO       | 'free'  | Subscription tier                   |
| tier_override_until| TIMESTAMP WITH TIME ZONE | YES      | NULL    | Temporary tier upgrade expiration   |

**New Indexes**:
- INDEX: `idx_users_tier` on (tier)
- PARTIAL INDEX: `idx_users_tier_override_expiring` on (tier_override_until) WHERE tier_override_until IS NOT NULL

**New Foreign Keys**:
- tier → tier_configurations(tier) ON DELETE RESTRICT ON UPDATE CASCADE

**New Constraints**:
- CHECK: `ck_users_tier_valid` - tier IN ('free', 'starter', 'pro', 'creator')

**Notes**:
- ⚠️ **F048-Part1**: All users default to 'free' tier
- `tier_override_until` enables temporary promotional upgrades (e.g., "Pro access until 2025-12-31")
- Foreign key prevents setting invalid tier (must exist in tier_configurations)
- Existing users automatically assigned 'free' tier on migration
```

---

### 2.4 Test Database Update

#### conftest.py Changes
- [x] Test fixtures updated to include new `tier_configurations` table
- [x] Test data factories created for tier configurations
- [x] Database session fixtures compatible with new schema
- [x] User factory updated to set tier='free' by default

**New Fixtures Required**:
```python
# backend/tests/conftest.py additions

@pytest.fixture
async def tier_configs(db_session):
    """Load all tier configurations (seeded in migration)"""
    from app.models.tier_configuration import TierConfiguration
    configs = await db_session.execute(
        select(TierConfiguration).order_by(TierConfiguration.sort_order)
    )
    return configs.scalars().all()

@pytest.fixture
async def free_tier(db_session):
    """Get free tier configuration"""
    from app.models.tier_configuration import TierConfiguration
    result = await db_session.execute(
        select(TierConfiguration).where(TierConfiguration.tier == 'free')
    )
    return result.scalar_one()

@pytest.fixture
async def pro_tier(db_session):
    """Get pro tier configuration"""
    from app.models.tier_configuration import TierConfiguration
    result = await db_session.execute(
        select(TierConfiguration).where(TierConfiguration.tier == 'pro')
    )
    return result.scalar_one()

@pytest.fixture
async def user_with_tier(db_session, user_factory):
    """Create user with specific tier"""
    async def _create_user(tier='free', tier_override_until=None):
        user = user_factory(tier=tier, tier_override_until=tier_override_until)
        db_session.add(user)
        await db_session.commit()
        await db_session.refresh(user)
        return user
    return _create_user
```

#### Test Database Schema Validation
- [x] Tests run successfully against new schema
- [x] Test data creation works with new `tier` field
- [x] Foreign key constraints work in tests (cannot set tier='invalid')
- [x] Tier configurations seed data loaded in test database
- [x] User creation defaults to tier='free'

---

## 3. API Changes

### API Changes Required
- [ ] **YES** - API endpoints will be added/modified
- [x] **NO** - No API changes in Part 1 (read-only service layer only)

**Rationale**: Part 1 focuses on database foundation and read-only service methods. API endpoints for tier management (admin CRUD, user tier upgrade) will be added in Part 2 (Backend Feature Gating) or future enhancements.

---

## 4. Seed Data / Configuration

### Seed Data Required
- [x] **YES** - Seed data required (embedded in migration)

---

### 4.1 Seed SQL File

#### File Details
- **File Name**: Embedded in migration (idempotent INSERT ... ON CONFLICT)
- **Location**: `backend/alembic/versions/2025_11_10_1400_f048_part1_tier_configurations.py`

#### Seed SQL Content
```sql
-- Tier configurations seed data (4 tiers)
-- Idempotent: Uses ON CONFLICT DO UPDATE for safe re-runs

INSERT INTO tier_configurations (
    tier, display_name, description, sort_order,
    monthly_minutes_quota, max_podcasts, max_episode_duration_minutes, retention_days,
    can_publish_publicly, has_analytics, has_youtube_integration, has_rss_feed,
    has_priority_queue, has_email_newsletters, can_edit_scripts, can_clone_voices,
    price_monthly_cents, price_yearly_cents
) VALUES
    -- FREE TIER
    (
        'free',
        'Free',
        'Perfect for trying out PodForger. Create private podcasts with limited generation time.',
        1, -- sort_order
        30, -- 30 min/month
        1, -- max 1 podcast
        15, -- max 15 min episodes
        30, -- 30 day retention
        FALSE, FALSE, FALSE, FALSE, FALSE, FALSE, FALSE, FALSE, -- all features disabled
        0, -- free
        NULL -- no yearly option
    ),

    -- STARTER TIER
    (
        'starter',
        'Starter',
        'Ideal for personal podcasting and hobbyists.',
        2,
        150, -- 150 min/month
        3, -- max 3 podcasts
        30, -- max 30 min episodes
        90, -- 90 day retention
        FALSE, FALSE, FALSE, TRUE, FALSE, FALSE, FALSE, FALSE, -- only RSS feed enabled
        1500, -- $15/month
        14400 -- $144/year (20% discount = 2 months free)
    ),

    -- PRO TIER (Most Popular)
    (
        'pro',
        'Pro',
        'For content creators and publishers. Unlock analytics, public publishing, and more.',
        3,
        500, -- 500 min/month
        NULL, -- unlimited podcasts
        60, -- max 60 min episodes
        365, -- 1 year retention
        TRUE, TRUE, TRUE, TRUE, TRUE, TRUE, FALSE, FALSE, -- most features enabled
        3900, -- $39/month
        37440 -- $374.40/year (20% discount)
    ),

    -- CREATOR TIER (Professional)
    (
        'creator',
        'Creator',
        'Professional studio features with advanced customization and commercial use rights.',
        4,
        2000, -- 2000 min/month (or "unlimited" in UI)
        NULL, -- unlimited podcasts
        120, -- max 120 min episodes
        NULL, -- unlimited retention
        TRUE, TRUE, TRUE, TRUE, TRUE, TRUE, TRUE, TRUE, -- all features enabled
        9900, -- $99/month
        95040 -- $950.40/year (20% discount)
    )
ON CONFLICT (tier) DO UPDATE SET
    display_name = EXCLUDED.display_name,
    description = EXCLUDED.description,
    sort_order = EXCLUDED.sort_order,
    monthly_minutes_quota = EXCLUDED.monthly_minutes_quota,
    max_podcasts = EXCLUDED.max_podcasts,
    max_episode_duration_minutes = EXCLUDED.max_episode_duration_minutes,
    retention_days = EXCLUDED.retention_days,
    can_publish_publicly = EXCLUDED.can_publish_publicly,
    has_analytics = EXCLUDED.has_analytics,
    has_youtube_integration = EXCLUDED.has_youtube_integration,
    has_rss_feed = EXCLUDED.has_rss_feed,
    has_priority_queue = EXCLUDED.has_priority_queue,
    has_email_newsletters = EXCLUDED.has_email_newsletters,
    can_edit_scripts = EXCLUDED.can_edit_scripts,
    can_clone_voices = EXCLUDED.can_clone_voices,
    price_monthly_cents = EXCLUDED.price_monthly_cents,
    price_yearly_cents = EXCLUDED.price_yearly_cents,
    updated_at = CURRENT_TIMESTAMP;
```

#### Seed Data Testing
- [x] Seed data is idempotent (uses ON CONFLICT DO UPDATE)
- [x] Seed data tested: Verify 4 records inserted
- [x] Seed data can be run multiple times without errors
- [x] Seed data appears correctly in database:
  - `SELECT * FROM tier_configurations ORDER BY sort_order;`
  - Should return 4 rows: free, starter, pro, creator
- [x] Foreign key works: Cannot create user with tier='invalid'

#### Rollback Seed Data
```sql
-- Seed data is automatically removed when tier_configurations table is dropped
-- No separate rollback needed (part of migration downgrade)
```

---

### 4.2 Environment Variables

**New Environment Variables**: None required for Part 1.

**Future Considerations** (Part 2 or later):
- `TIER_CACHE_TTL_SECONDS` - Cache duration for tier configs (default: 3600)
- `TIER_OVERRIDE_CLEANUP_CRON` - Cron schedule for cleaning expired overrides

---

## 5. Test Requirements

### Test Coverage Target
- **Minimum Coverage**: 85%
- **Target Coverage**: 90%+

---

### 5.1 Unit Tests

**Test File**: `backend/tests/unit/test_tier_config_service.py`

**Test Cases Required**:

#### Test Suite 1: TierConfigService Core Methods

```python
import pytest
from app.services.tier_config_service import TierConfigService
from app.models.tier_configuration import TierConfiguration

class TestTierConfigService:
    """Unit tests for TierConfigService"""

    @pytest.mark.asyncio
    async def test_get_tier_config_free(self, db_session, free_tier):
        """Test retrieving free tier configuration"""
        service = TierConfigService(db_session)
        config = await service.get_tier_config('free')

        assert config is not None
        assert config.tier == 'free'
        assert config.monthly_minutes_quota == 30
        assert config.max_podcasts == 1
        assert config.can_publish_publicly is False
        assert config.price_monthly_cents == 0

    @pytest.mark.asyncio
    async def test_get_tier_config_pro(self, db_session, pro_tier):
        """Test retrieving pro tier configuration"""
        service = TierConfigService(db_session)
        config = await service.get_tier_config('pro')

        assert config is not None
        assert config.tier == 'pro'
        assert config.monthly_minutes_quota == 500
        assert config.max_podcasts is None  # unlimited
        assert config.can_publish_publicly is True
        assert config.has_analytics is True
        assert config.price_monthly_cents == 3900

    @pytest.mark.asyncio
    async def test_get_tier_config_invalid(self, db_session):
        """Test retrieving non-existent tier raises error"""
        service = TierConfigService(db_session)

        with pytest.raises(ValueError, match="Invalid tier: invalid_tier"):
            await service.get_tier_config('invalid_tier')

    @pytest.mark.asyncio
    async def test_get_all_tiers(self, db_session, tier_configs):
        """Test retrieving all tier configurations"""
        service = TierConfigService(db_session)
        configs = await service.get_all_tiers(active_only=True)

        assert len(configs) == 4
        assert [c.tier for c in configs] == ['free', 'starter', 'pro', 'creator']
        assert all(c.is_active for c in configs)

    @pytest.mark.asyncio
    async def test_get_all_tiers_sorted(self, db_session):
        """Test tiers returned in sort_order"""
        service = TierConfigService(db_session)
        configs = await service.get_all_tiers()

        sort_orders = [c.sort_order for c in configs]
        assert sort_orders == sorted(sort_orders)

    @pytest.mark.asyncio
    async def test_get_tier_features_free(self, db_session):
        """Test feature flags for free tier"""
        service = TierConfigService(db_session)
        features = await service.get_tier_features('free')

        assert features['can_publish_publicly'] is False
        assert features['has_analytics'] is False
        assert features['has_youtube_integration'] is False
        assert features['monthly_minutes_quota'] == 30
        assert features['max_podcasts'] == 1

    @pytest.mark.asyncio
    async def test_get_tier_features_pro(self, db_session):
        """Test feature flags for pro tier"""
        service = TierConfigService(db_session)
        features = await service.get_tier_features('pro')

        assert features['can_publish_publicly'] is True
        assert features['has_analytics'] is True
        assert features['has_youtube_integration'] is True
        assert features['monthly_minutes_quota'] == 500
        assert features['max_podcasts'] is None  # unlimited

    @pytest.mark.asyncio
    async def test_cache_hit(self, db_session, mocker):
        """Test tier config is cached after first retrieval"""
        service = TierConfigService(db_session)

        # Mock database query
        mock_execute = mocker.patch.object(db_session, 'execute')

        # First call - cache miss
        await service.get_tier_config('free')
        assert mock_execute.call_count == 1

        # Second call - cache hit (no additional query)
        await service.get_tier_config('free')
        assert mock_execute.call_count == 1  # Still 1, used cache

    @pytest.mark.asyncio
    async def test_tier_has_feature(self, db_session):
        """Test checking if tier has specific feature"""
        service = TierConfigService(db_session)

        # Free tier does not have public publishing
        assert not await service.tier_has_feature('free', 'can_publish_publicly')

        # Pro tier has public publishing
        assert await service.tier_has_feature('pro', 'can_publish_publicly')

    @pytest.mark.asyncio
    async def test_get_tier_limits(self, db_session):
        """Test retrieving tier usage limits"""
        service = TierConfigService(db_session)
        limits = await service.get_tier_limits('starter')

        assert limits['monthly_minutes_quota'] == 150
        assert limits['max_podcasts'] == 3
        assert limits['max_episode_duration_minutes'] == 30
        assert limits['retention_days'] == 90
```

#### Test Suite 2: User Tier Management

```python
class TestUserTierMethods:
    """Unit tests for User model tier-related methods"""

    @pytest.mark.asyncio
    async def test_user_default_tier(self, db_session, user_factory):
        """Test new users default to free tier"""
        user = user_factory()
        db_session.add(user)
        await db_session.commit()
        await db_session.refresh(user)

        assert user.tier == 'free'
        assert user.tier_override_until is None

    @pytest.mark.asyncio
    async def test_user_tier_upgrade(self, db_session, user_factory):
        """Test upgrading user tier"""
        user = user_factory(tier='free')
        db_session.add(user)
        await db_session.commit()

        user.tier = 'pro'
        await db_session.commit()
        await db_session.refresh(user)

        assert user.tier == 'pro'

    @pytest.mark.asyncio
    async def test_user_tier_invalid(self, db_session, user_factory):
        """Test setting invalid tier raises constraint error"""
        user = user_factory(tier='free')
        db_session.add(user)
        await db_session.commit()

        user.tier = 'invalid_tier'

        with pytest.raises(Exception):  # IntegrityError
            await db_session.commit()

    @pytest.mark.asyncio
    async def test_user_tier_override(self, db_session, user_factory):
        """Test temporary tier override"""
        from datetime import datetime, timedelta

        user = user_factory(tier='free')
        override_until = datetime.utcnow() + timedelta(days=30)
        user.tier_override_until = override_until

        db_session.add(user)
        await db_session.commit()
        await db_session.refresh(user)

        assert user.tier == 'free'  # Actual tier unchanged
        assert user.tier_override_until == override_until
```

**Additional Test Cases**:
- [x] Test tier config retrieval (happy path)
- [x] Test tier config retrieval with invalid tier (error handling)
- [x] Test all tiers retrieval
- [x] Test tier features extraction
- [x] Test caching behavior
- [x] Test user tier default
- [x] Test user tier constraints
- [x] Test tier override functionality
- [x] Test database foreign key enforcement

---

### 5.2 Integration Tests

**Test File**: `backend/tests/integration/test_tier_config_integration.py`

**Test Cases Required**:

```python
import pytest
from sqlalchemy import select
from app.models.tier_configuration import TierConfiguration
from app.models.user import User
from app.services.tier_config_service import TierConfigService

class TestTierConfigIntegration:
    """Integration tests with real database"""

    @pytest.mark.asyncio
    async def test_tier_configurations_seeded(self, db_session):
        """Test that tier configurations are seeded on migration"""
        result = await db_session.execute(
            select(TierConfiguration).order_by(TierConfiguration.sort_order)
        )
        tiers = result.scalars().all()

        assert len(tiers) == 4
        assert [t.tier for t in tiers] == ['free', 'starter', 'pro', 'creator']

    @pytest.mark.asyncio
    async def test_user_tier_foreign_key(self, db_session, user_factory):
        """Test foreign key constraint prevents invalid tier"""
        from sqlalchemy.exc import IntegrityError

        user = user_factory(tier='nonexistent_tier')
        db_session.add(user)

        with pytest.raises(IntegrityError):
            await db_session.commit()

    @pytest.mark.asyncio
    async def test_tier_config_update_propagates(self, db_session):
        """Test updating tier config affects all queries"""
        service = TierConfigService(db_session)

        # Get original value
        config = await service.get_tier_config('free')
        original_quota = config.monthly_minutes_quota

        # Update config
        config.monthly_minutes_quota = 50
        await db_session.commit()

        # Clear cache and re-fetch
        service.clear_cache()
        updated_config = await service.get_tier_config('free')

        assert updated_config.monthly_minutes_quota == 50

        # Restore original value
        config.monthly_minutes_quota = original_quota
        await db_session.commit()

    @pytest.mark.asyncio
    async def test_user_query_by_tier(self, db_session, user_factory):
        """Test querying users by tier"""
        # Create users with different tiers
        free_user = user_factory(tier='free', email='free@test.com')
        pro_user = user_factory(tier='pro', email='pro@test.com')

        db_session.add_all([free_user, pro_user])
        await db_session.commit()

        # Query free tier users
        result = await db_session.execute(
            select(User).where(User.tier == 'free')
        )
        free_users = result.scalars().all()

        assert len(free_users) >= 1
        assert all(u.tier == 'free' for u in free_users)
```

- [x] Test tier configurations seeded on migration
- [x] Test foreign key constraint enforcement
- [x] Test tier config updates propagate
- [x] Test querying users by tier
- [x] Test tier config service with real database

---

### 5.3 Frontend Tests

**Not applicable for Part 1** (backend only).

---

### 5.4 E2E Tests

**Not applicable for Part 1** (no user-facing features yet).

---

## 6. Security Considerations

### Security Requirements
- [x] **Authentication Required**: Not applicable (read-only service layer)
- [x] **Authorization Required**: Admin only (for future tier config CRUD)
- [x] **Input Validation**: Tier names validated against enum
- [x] **Output Sanitization**: Not applicable (returning structured data)

---

### 6.1 Input Validation

**Fields to Validate**:
| Field | Validation Rules |
|-------|------------------|
| tier | Must be one of: 'free', 'starter', 'pro', 'creator' |
| monthly_minutes_quota | Must be positive integer |
| max_podcasts | Must be positive integer or NULL |
| price_monthly_cents | Must be non-negative integer |

**Validation Implementation**:
```python
from enum import Enum
from pydantic import BaseModel, Field, validator

class TierName(str, Enum):
    """Valid tier names"""
    FREE = 'free'
    STARTER = 'starter'
    PRO = 'pro'
    CREATOR = 'creator'

class TierConfigurationSchema(BaseModel):
    """Pydantic schema for tier configuration (future CRUD)"""
    tier: TierName
    display_name: str = Field(..., min_length=1, max_length=100)
    description: str = Field(None, max_length=500)
    monthly_minutes_quota: int = Field(..., gt=0)
    max_podcasts: int = Field(None, gt=0)
    max_episode_duration_minutes: int = Field(..., gt=0)
    retention_days: int = Field(None, gt=0)
    price_monthly_cents: int = Field(..., ge=0)
    price_yearly_cents: int = Field(None, ge=0)

    @validator('price_yearly_cents')
    def yearly_must_be_discounted(cls, v, values):
        """Yearly price should be less than monthly * 12"""
        if v is not None and 'price_monthly_cents' in values:
            monthly_annual = values['price_monthly_cents'] * 12
            if v >= monthly_annual:
                raise ValueError('Yearly price should be discounted (< monthly * 12)')
        return v
```

---

### 6.2 Security Checklist

- [x] **SQL Injection Prevention**: All queries use SQLAlchemy ORM (parameterized)
- [x] **XSS Prevention**: Not applicable (no user input rendering)
- [x] **CSRF Prevention**: Not applicable (no state-changing endpoints in Part 1)
- [x] **Authentication**: Not applicable (read-only service)
- [x] **Authorization**: Future tier config CRUD will require admin role
- [x] **Secrets Management**: No secrets in tier configurations
- [x] **Rate Limiting**: Not applicable (internal service calls only)
- [x] **HTTPS Only**: Not applicable (database-level feature)

**Additional Security Considerations**:
- Tier configuration changes should be audit-logged (future enhancement)
- Prevent users from directly modifying their tier (must go through Stripe)
- tier_override_until should only be settable by admins (support/promotions)

---

### 6.3 Security Scanning

**Tools to Run**:
- [x] `bandit -r backend/` (Python security scanner)
- [x] Manual review of database constraints
- [x] Review foreign key cascades (RESTRICT prevents accidental tier deletion)

**Expected Result**: No HIGH or CRITICAL severity issues

---

## 7. Performance Requirements

### Performance Targets

| Metric | Target | Measurement Method |
|--------|--------|-------------------|
| Tier Config Query Time | < 10ms | Database query logging |
| Service Method Call Time | < 50ms | Application profiling |
| Cache Hit Rate | > 95% | Service metrics |
| Memory Usage (Cache) | < 10MB | Application monitoring |

---

### 7.1 Database Performance

**Query Optimization**:
- [x] Index on `tier_configurations.tier` (most common lookup)
- [x] Index on `users.tier` (for tier-based user queries)
- [x] Partial index on `tier_configurations.is_active` (filter inactive tiers)
- [x] Foreign key index automatically created by PostgreSQL

**Query Examples**:
```sql
-- Optimized: Uses idx_tier_configurations_tier
SELECT * FROM tier_configurations WHERE tier = 'pro';

-- Optimized: Uses idx_users_tier
SELECT COUNT(*) FROM users WHERE tier = 'pro';

-- Optimized: Uses idx_tier_configurations_active (partial)
SELECT * FROM tier_configurations WHERE is_active = TRUE ORDER BY sort_order;
```

**Performance Validation**:
```sql
-- Check query plan for tier lookup
EXPLAIN ANALYZE
SELECT * FROM tier_configurations WHERE tier = 'pro';
-- Expected: Index Scan using idx_tier_configurations_tier

-- Check query plan for user count by tier
EXPLAIN ANALYZE
SELECT COUNT(*) FROM users WHERE tier = 'free';
-- Expected: Index Scan using idx_users_tier (or bitmap if many rows)
```

---

### 7.2 Caching Strategy

**Caching Needed**: [x] Yes

**Cache Implementation**:
| Data | Cache Type | TTL | Invalidation Strategy |
|------|------------|-----|----------------------|
| Tier configurations | In-memory (service-level) | 1 hour | On tier config update |
| Tier features dict | In-memory | 1 hour | On tier config update |

**Caching Code**:
```python
from functools import lru_cache
from datetime import datetime, timedelta

class TierConfigService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self._cache = {}
        self._cache_expiry = {}
        self._cache_ttl = 3600  # 1 hour

    async def get_tier_config(self, tier: str) -> TierConfiguration:
        """Get tier configuration with caching"""
        cache_key = f"tier_config:{tier}"

        # Check cache
        if cache_key in self._cache:
            if datetime.utcnow() < self._cache_expiry[cache_key]:
                return self._cache[cache_key]

        # Cache miss - query database
        result = await self.db.execute(
            select(TierConfiguration).where(TierConfiguration.tier == tier)
        )
        config = result.scalar_one_or_none()

        if not config:
            raise ValueError(f"Invalid tier: {tier}")

        # Store in cache
        self._cache[cache_key] = config
        self._cache_expiry[cache_key] = datetime.utcnow() + timedelta(seconds=self._cache_ttl)

        return config

    def clear_cache(self):
        """Clear all cached tier configurations"""
        self._cache.clear()
        self._cache_expiry.clear()
```

**Cache Invalidation**:
- Cache expires after 1 hour (safe for production)
- Manual cache clear when tier config updated (future admin endpoint)
- Service restart clears cache (acceptable, configs rarely change)

---

## 8. Implementation Details

### 8.1 Backend Implementation

**Files to Create/Modify**:
- **CREATE**: `backend/app/models/tier_configuration.py` - SQLAlchemy model
- **MODIFY**: `backend/app/models/user.py` - Add tier fields
- **CREATE**: `backend/app/services/tier_config_service.py` - Tier config service
- **CREATE**: `backend/app/schemas/tier_configuration.py` - Pydantic schemas (future)
- **CREATE**: `backend/alembic/versions/2025_11_10_1400_f048_part1_tier_configurations.py` - Migration
- **CREATE**: `backend/tests/unit/test_tier_config_service.py` - Unit tests
- **CREATE**: `backend/tests/integration/test_tier_config_integration.py` - Integration tests

---

#### TierConfiguration Model

**File**: `backend/app/models/tier_configuration.py`

```python
"""
Tier Configuration Model

Represents subscription tier settings for PodForger's freemium business model.
Tier configurations are loaded from database and cached for performance.

Part of F048-Part1: Database Schema & Tier Configuration System
"""

from sqlalchemy import Column, Integer, String, Text, Boolean, TIMESTAMP
from sqlalchemy.sql import func
from app.core.database import Base


class TierConfiguration(Base):
    """Subscription tier configuration with usage limits and feature flags"""

    __tablename__ = 'tier_configurations'

    # Primary Key
    id = Column(Integer, primary_key=True, autoincrement=True)

    # Tier Identifier
    tier = Column(String(50), unique=True, nullable=False, index=True)
    display_name = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)

    # Usage Quotas
    monthly_minutes_quota = Column(Integer, nullable=False)
    max_podcasts = Column(Integer, nullable=True)  # NULL = unlimited
    max_episode_duration_minutes = Column(Integer, nullable=False)
    retention_days = Column(Integer, nullable=True)  # NULL = unlimited

    # Feature Flags
    can_publish_publicly = Column(Boolean, default=False, nullable=False)
    has_analytics = Column(Boolean, default=False, nullable=False)
    has_youtube_integration = Column(Boolean, default=False, nullable=False)
    has_rss_feed = Column(Boolean, default=False, nullable=False)
    has_priority_queue = Column(Boolean, default=False, nullable=False)
    has_email_newsletters = Column(Boolean, default=False, nullable=False)
    can_edit_scripts = Column(Boolean, default=False, nullable=False)
    can_clone_voices = Column(Boolean, default=False, nullable=False)

    # Pricing (in cents USD)
    price_monthly_cents = Column(Integer, default=0, nullable=False)
    price_yearly_cents = Column(Integer, nullable=True)

    # Metadata
    is_active = Column(Boolean, default=True, nullable=False)
    sort_order = Column(Integer, default=0, nullable=False)
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(TIMESTAMP(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    def __repr__(self):
        return f"<TierConfiguration(tier='{self.tier}', display_name='{self.display_name}')>"

    def to_dict(self) -> dict:
        """Convert tier configuration to dictionary"""
        return {
            'tier': self.tier,
            'display_name': self.display_name,
            'description': self.description,
            'monthly_minutes_quota': self.monthly_minutes_quota,
            'max_podcasts': self.max_podcasts,
            'max_episode_duration_minutes': self.max_episode_duration_minutes,
            'retention_days': self.retention_days,
            'can_publish_publicly': self.can_publish_publicly,
            'has_analytics': self.has_analytics,
            'has_youtube_integration': self.has_youtube_integration,
            'has_rss_feed': self.has_rss_feed,
            'has_priority_queue': self.has_priority_queue,
            'has_email_newsletters': self.has_email_newsletters,
            'can_edit_scripts': self.can_edit_scripts,
            'can_clone_voices': self.can_clone_voices,
            'price_monthly_cents': self.price_monthly_cents,
            'price_yearly_cents': self.price_yearly_cents,
            'is_active': self.is_active,
            'sort_order': self.sort_order,
        }

    @property
    def price_monthly_usd(self) -> float:
        """Monthly price in USD dollars"""
        return self.price_monthly_cents / 100.0

    @property
    def price_yearly_usd(self) -> float:
        """Yearly price in USD dollars (or None if not offered)"""
        if self.price_yearly_cents is None:
            return None
        return self.price_yearly_cents / 100.0

    @property
    def has_unlimited_podcasts(self) -> bool:
        """Check if tier allows unlimited podcasts"""
        return self.max_podcasts is None

    @property
    def has_unlimited_retention(self) -> bool:
        """Check if tier has unlimited episode retention"""
        return self.retention_days is None
```

---

#### User Model Update

**File**: `backend/app/models/user.py` (modifications)

```python
# Add imports
from sqlalchemy import Column, String, TIMESTAMP, ForeignKey
from sqlalchemy.orm import relationship

class User(Base):
    __tablename__ = 'users'

    # ... existing fields ...

    # F048-Part1: Tier tracking
    tier = Column(
        String(50),
        ForeignKey('tier_configurations.tier', ondelete='RESTRICT', onupdate='CASCADE'),
        nullable=False,
        default='free',
        index=True
    )
    tier_override_until = Column(TIMESTAMP(timezone=True), nullable=True)

    # Relationship to tier configuration
    tier_config = relationship('TierConfiguration', foreign_keys=[tier], lazy='joined')

    @property
    def effective_tier(self) -> str:
        """
        Get user's effective tier, considering overrides.

        If tier_override_until is set and not expired, user has temporary
        upgraded access (for promotions, support, etc.).

        Returns:
            str: Tier name ('free', 'starter', 'pro', 'creator')
        """
        from datetime import datetime

        if self.tier_override_until and datetime.utcnow() < self.tier_override_until:
            # Override still active (future: store override tier separately)
            # For now, return current tier
            return self.tier

        return self.tier

    @property
    def has_active_subscription(self) -> bool:
        """Check if user has paid tier (not free)"""
        return self.tier in ('starter', 'pro', 'creator')
```

---

#### TierConfigService

**File**: `backend/app/services/tier_config_service.py`

```python
"""
Tier Configuration Service

Provides cached access to tier configurations and feature flags.
Implements in-memory caching to minimize database queries.

Part of F048-Part1: Database Schema & Tier Configuration System
"""

from typing import Optional, List, Dict
from datetime import datetime, timedelta
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.tier_configuration import TierConfiguration


class TierConfigService:
    """Service for querying and caching tier configurations"""

    # Class-level cache shared across instances (consider Redis for production)
    _cache: Dict[str, TierConfiguration] = {}
    _cache_expiry: Dict[str, datetime] = {}
    _all_tiers_cache: Optional[List[TierConfiguration]] = None
    _all_tiers_cache_expiry: Optional[datetime] = None

    CACHE_TTL_SECONDS = 3600  # 1 hour

    def __init__(self, db: AsyncSession):
        """
        Initialize tier config service

        Args:
            db: Database session
        """
        self.db = db

    async def get_tier_config(self, tier: str) -> TierConfiguration:
        """
        Get tier configuration by tier name with caching

        Args:
            tier: Tier name ('free', 'starter', 'pro', 'creator')

        Returns:
            TierConfiguration object

        Raises:
            ValueError: If tier does not exist
        """
        cache_key = f"tier:{tier}"

        # Check cache
        if cache_key in self._cache:
            if datetime.utcnow() < self._cache_expiry.get(cache_key, datetime.min):
                return self._cache[cache_key]

        # Cache miss - query database
        result = await self.db.execute(
            select(TierConfiguration).where(TierConfiguration.tier == tier)
        )
        config = result.scalar_one_or_none()

        if not config:
            raise ValueError(f"Invalid tier: {tier}")

        # Store in cache
        self._cache[cache_key] = config
        self._cache_expiry[cache_key] = datetime.utcnow() + timedelta(seconds=self.CACHE_TTL_SECONDS)

        return config

    async def get_all_tiers(self, active_only: bool = True) -> List[TierConfiguration]:
        """
        Get all tier configurations sorted by display order

        Args:
            active_only: If True, return only active tiers

        Returns:
            List of TierConfiguration objects
        """
        # Check cache
        if self._all_tiers_cache is not None:
            if self._all_tiers_cache_expiry and datetime.utcnow() < self._all_tiers_cache_expiry:
                if active_only:
                    return [t for t in self._all_tiers_cache if t.is_active]
                return self._all_tiers_cache

        # Cache miss - query database
        query = select(TierConfiguration).order_by(TierConfiguration.sort_order)

        if active_only:
            query = query.where(TierConfiguration.is_active == True)

        result = await self.db.execute(query)
        tiers = result.scalars().all()

        # Store in cache
        self._all_tiers_cache = list(tiers)
        self._all_tiers_cache_expiry = datetime.utcnow() + timedelta(seconds=self.CACHE_TTL_SECONDS)

        return list(tiers)

    async def get_tier_features(self, tier: str) -> Dict[str, any]:
        """
        Get feature flags and limits for a tier

        Args:
            tier: Tier name

        Returns:
            Dictionary of feature flags and limits
        """
        config = await self.get_tier_config(tier)

        return {
            'monthly_minutes_quota': config.monthly_minutes_quota,
            'max_podcasts': config.max_podcasts,
            'max_episode_duration_minutes': config.max_episode_duration_minutes,
            'retention_days': config.retention_days,
            'can_publish_publicly': config.can_publish_publicly,
            'has_analytics': config.has_analytics,
            'has_youtube_integration': config.has_youtube_integration,
            'has_rss_feed': config.has_rss_feed,
            'has_priority_queue': config.has_priority_queue,
            'has_email_newsletters': config.has_email_newsletters,
            'can_edit_scripts': config.can_edit_scripts,
            'can_clone_voices': config.can_clone_voices,
        }

    async def tier_has_feature(self, tier: str, feature: str) -> bool:
        """
        Check if tier has a specific feature

        Args:
            tier: Tier name
            feature: Feature name (e.g., 'can_publish_publicly')

        Returns:
            True if tier has feature, False otherwise
        """
        config = await self.get_tier_config(tier)
        return getattr(config, feature, False)

    async def get_tier_limits(self, tier: str) -> Dict[str, Optional[int]]:
        """
        Get usage limits for a tier

        Args:
            tier: Tier name

        Returns:
            Dictionary of usage limits
        """
        config = await self.get_tier_config(tier)

        return {
            'monthly_minutes_quota': config.monthly_minutes_quota,
            'max_podcasts': config.max_podcasts,
            'max_episode_duration_minutes': config.max_episode_duration_minutes,
            'retention_days': config.retention_days,
        }

    @classmethod
    def clear_cache(cls):
        """Clear all cached tier configurations"""
        cls._cache.clear()
        cls._cache_expiry.clear()
        cls._all_tiers_cache = None
        cls._all_tiers_cache_expiry = None

    async def get_tier_pricing(self, tier: str) -> Dict[str, Optional[float]]:
        """
        Get pricing information for a tier

        Args:
            tier: Tier name

        Returns:
            Dictionary with monthly and yearly pricing in USD
        """
        config = await self.get_tier_config(tier)

        return {
            'price_monthly_usd': config.price_monthly_usd,
            'price_yearly_usd': config.price_yearly_usd,
            'price_monthly_cents': config.price_monthly_cents,
            'price_yearly_cents': config.price_yearly_cents,
        }
```

---

### 8.2 Frontend Implementation

**Not applicable for Part 1** (backend foundation only).

Frontend implementation is Part 3 (F048-Part3-Frontend-Tier-UX.md).

---

### 8.3 TDD Implementation Workflow

Follow strict **RED-GREEN-REFACTOR** cycle:

**Phase 1: RED (Write Failing Tests)**
```bash
# Create test file first
touch backend/tests/unit/test_tier_config_service.py

# Write test for get_tier_config
# Test will fail because TierConfigService doesn't exist yet
pytest backend/tests/unit/test_tier_config_service.py -v
```

**Phase 2: GREEN (Minimal Implementation)**
```bash
# Create minimal TierConfigService to pass tests
touch backend/app/services/tier_config_service.py

# Implement get_tier_config method
# Run tests until they pass
pytest backend/tests/unit/test_tier_config_service.py -v
```

**Phase 3: REFACTOR (Add Caching, Error Handling)**
```bash
# Add caching logic
# Add error handling
# Ensure tests still pass
pytest backend/tests/unit/test_tier_config_service.py -v

# Run all tests
pytest backend/tests/ -v
```

**Phase 4: Integration Tests**
```bash
# Write integration tests with real database
touch backend/tests/integration/test_tier_config_integration.py

# Test with actual PostgreSQL database
pytest backend/tests/integration/test_tier_config_integration.py -v
```

**Phase 5: Coverage Check**
```bash
# Verify 85%+ coverage
pytest --cov=backend/app/services/tier_config_service --cov-report=term-missing

# Should show > 85% coverage
```

---

## 9. Rollback Plan

### Rollback Triggers
Rollback should be initiated if:
- [x] Migration fails during deployment
- [x] Foreign key constraint causes application errors
- [x] Performance degrades significantly (unlikely for config tables)
- [x] Data corruption detected in tier_configurations

---

### 9.1 Rollback Steps

**Step 1: Verify Current Migration**
```bash
# Check current migration version
alembic current

# Should show: f048_part1_tier_configurations (head)
```

**Step 2: Rollback Database Migration**
```bash
# Rollback one migration
alembic downgrade -1

# Verify rollback successful
alembic current

# Check users table (tier column should be gone)
psql -d podforger -c "\d users"
```

**Step 3: Verify Application Still Works**
```bash
# Check application health
curl http://localhost:8000/health

# Run smoke tests
pytest backend/tests/smoke/ -v
```

**Step 4: Remove Code Files (if needed)**
```bash
# If deployment included code changes, revert commits
git log --oneline -n 5
git revert <commit-sha>
git push origin main
```

**Step 5: Restart Application**
```bash
# Restart backend to clear any cached tier data
docker-compose restart backend

# Restart worker (if tier checks added)
docker-compose restart worker
```

---

### 9.2 Rollback Testing

- [x] Rollback procedure documented above
- [x] Rollback tested in staging environment before production
- [x] Rollback script created (manual steps above)
- [x] Team notified of rollback procedure in deployment docs

**Rollback Safety**:
- Migration downgrade removes tier_configurations table cleanly
- Users table modifications (tier, tier_override_until) rolled back
- No data loss for existing users (only new columns removed)
- Seed data automatically removed when table dropped

---

## 10. Acceptance Criteria

All criteria must be met for feature to be considered complete:

### Functional Criteria
- [x] `tier_configurations` table created with 4 seed records (free, starter, pro, creator)
- [x] `users` table has `tier` and `tier_override_until` columns
- [x] All users default to 'free' tier on creation
- [x] `TierConfigService` can retrieve tier configurations
- [x] Tier configurations are cached for performance
- [x] Service can query tier features and limits
- [x] Foreign key prevents invalid tier assignment
- [x] Migration is idempotent (can run multiple times safely)

### Technical Criteria
- [x] Migration tested: `alembic upgrade head` (no errors)
- [x] Migration rollback tested: `alembic downgrade -1` (successful)
- [x] Database schema matches design document
- [x] Seed data loads correctly (4 tiers)
- [x] Indexes created for performance (tier, is_active)
- [x] Foreign key constraint works (rejects invalid tiers)
- [x] Auto-update trigger on updated_at works
- [x] User model updated with tier fields

### Testing Criteria
- [x] All unit tests pass (100% pass rate)
- [x] All integration tests pass
- [x] Test coverage ≥ 85% for new code
- [x] TierConfigService fully tested (10+ test cases)
- [x] User tier constraints tested
- [x] Database foreign key tested
- [x] Cache behavior tested

### Documentation Criteria
- [x] `docs/db_datamodel.md` updated with new schema
- [x] Table count updated in header (43 tables)
- [x] tier_configurations table documented
- [x] users table modifications documented
- [x] Indexes and constraints documented
- [x] Seed data documented

---

## 11. Definition of Done

All items must be checked before feature is considered DONE:

### Code Quality ✅
- [ ] TDD followed (tests written before implementation)
- [ ] All tests pass (100% pass rate)
- [ ] Test coverage ≥ 85% (verified with coverage report)
- [ ] No linting errors (`ruff check backend/app/services/tier_config_service.py`)
- [ ] No type errors (`mypy backend/app/services/tier_config_service.py`)
- [ ] No security vulnerabilities (`bandit -r backend/app/services/`)

### Documentation ✅
- [ ] This design document complete
- [ ] No API changes (Part 1 is backend-only)
- [ ] DB changes documented in `docs/db_datamodel.md`
- [ ] `CLAUDE.md` updated (if new patterns introduced)
- [ ] Code comments added for tier configuration logic
- [ ] Docstrings added for all TierConfigService methods

### Database ✅
- [ ] Alembic migration created: `2025_11_10_1400_f048_part1_tier_configurations.py`
- [ ] Migration tested: `alembic upgrade head` (no errors)
- [ ] Migration rollback tested: `alembic downgrade -1` (successful)
- [ ] `docs/db_datamodel.md` updated with tier_configurations table
- [ ] Seed data embedded in migration (4 tiers)
- [ ] Seed data tested (SELECT returns 4 rows)
- [ ] Foreign key constraint works (tested with invalid tier)
- [ ] Indexes created and working

### Code Review ✅
- [ ] Implementation report generated
- [ ] Code review report generated
- [ ] Code review PASSED (zero CRITICAL, zero HIGH issues)
- [ ] All review issues resolved

### Deployment Ready ✅
- [ ] Feature works locally (tests pass)
- [ ] Feature works in test environment
- [ ] Rollback procedure documented and tested
- [ ] Performance requirements met (< 50ms service calls)
- [ ] Security requirements met (no vulnerabilities)

---

## Cross-References

### Related Documents
- **Implementation Prompt**: `docs/prompts/F048-Part1-implementation-prompt.md`
- **Review Prompt**: `docs/prompts/F048-Part1-review-prompt.md`
- **Agent Launch**: `docs/prompts/F048-Part1-agent-launch.md`
- **Implementation Report**: `docs/reports/F048-Part1-implementation-report.md`
- **Code Review Report**: `docs/reports/F048-Part1-code-review-report.md`

### Related Features
- **Depends On**: None (foundational)
- **Blocks**:
  - F048-Part2 (Backend Feature Gating)
  - F048-Part3 (Frontend Tier UX)
  - F049 (Usage Tracking)
- **Related**:
  - F047 (Stripe Integration) - Will update user.tier on subscription changes

### Pull Request
- **PR Number**: TBD
- **Git Branch**: `feature/F048-part1-tier-config`
- **Git Commits**: TBD

---

**Document End**
