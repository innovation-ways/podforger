# F048: Database Schema - Tier Configurations

**Feature**: F048 - Subscription Tier Implementation
**Component**: Database Layer
**Created**: 2025-11-18

---

## Overview

F048 introduces **1 new table** (`tier_configurations`) and **1 schema modification** (`podcasts.read_only`) to support tier-based feature access control and quota enforcement.

**Key Design Principle**: Derive user tier from active subscription (F047), not store in users table.

---

## New Tables

### `tier_configurations`

**Purpose**: Store feature limits and capabilities for each subscription tier

**Schema**:
```sql
CREATE TABLE tier_configurations (
    id SERIAL PRIMARY KEY,
    tier_name VARCHAR(50) NOT NULL UNIQUE,  -- 'free', 'pro', 'creator'
    display_name VARCHAR(100) NOT NULL,     -- 'Free Tier', 'Pro Tier'
    description TEXT,                       -- Marketing description

    -- Quota Limits
    monthly_minutes_quota INTEGER NOT NULL,           -- Monthly audio generation allowance (minutes)
    max_podcasts INTEGER,                             -- NULL = unlimited
    max_episode_duration_minutes INTEGER NOT NULL,    -- Maximum single episode length
    retention_days INTEGER NOT NULL,                  -- Episode retention period

    -- Feature Gates (Pro-only features)
    can_publish_publicly BOOLEAN DEFAULT FALSE,       -- Public library access
    has_analytics BOOLEAN DEFAULT FALSE,              -- Analytics dashboard
    has_youtube_integration BOOLEAN DEFAULT FALSE,    -- YouTube auto-upload
    has_rss_feeds BOOLEAN DEFAULT FALSE,              -- RSS feed generation

    -- Metadata
    is_active BOOLEAN DEFAULT TRUE,                   -- Enable/disable tier
    sort_order INTEGER DEFAULT 0,                     -- Display order on pricing page
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_tier_configurations_tier_name ON tier_configurations(tier_name);
CREATE INDEX idx_tier_configurations_is_active ON tier_configurations(is_active) WHERE is_active = TRUE;
```

**Constraints**:
- `tier_name` must be unique (enforced by UNIQUE constraint)
- `tier_name` must be lowercase (enforced by application logic)
- `monthly_minutes_quota` must be > 0
- `max_episode_duration_minutes` must be > 0
- `retention_days` must be > 0

**Indexes**:
- `idx_tier_configurations_tier_name` - Fast tier lookup by name
- `idx_tier_configurations_is_active` - Filter active tiers on pricing page

**Seed Data**:
```sql
-- Free Tier
INSERT INTO tier_configurations (
    tier_name, display_name, description,
    monthly_minutes_quota, max_podcasts, max_episode_duration_minutes, retention_days,
    can_publish_publicly, has_analytics, has_youtube_integration, has_rss_feeds,
    is_active, sort_order
) VALUES (
    'free',
    'Free Tier',
    'Perfect for trying out PodForger with limited monthly minutes',
    30,           -- 30 min/month
    3,            -- Max 3 podcasts
    15,           -- Max 15 min/episode
    60,           -- 60 days retention
    FALSE, FALSE, FALSE, FALSE,  -- All Pro features disabled
    TRUE, 1
);

-- Pro Tier
INSERT INTO tier_configurations (
    tier_name, display_name, description,
    monthly_minutes_quota, max_podcasts, max_episode_duration_minutes, retention_days,
    can_publish_publicly, has_analytics, has_youtube_integration, has_rss_feeds,
    is_active, sort_order
) VALUES (
    'pro',
    'Pro Tier',
    'Full access with generous monthly minutes and all premium features',
    240,          -- 240 min/month (one 60min episode per week)
    NULL,         -- Unlimited podcasts
    60,           -- Max 60 min/episode
    365,          -- 1 year retention
    TRUE, TRUE, TRUE, TRUE,  -- All Pro features enabled
    TRUE, 2
);

-- Creator Tier (Placeholder)
INSERT INTO tier_configurations (
    tier_name, display_name, description,
    monthly_minutes_quota, max_podcasts, max_episode_duration_minutes, retention_days,
    can_publish_publicly, has_analytics, has_youtube_integration, has_rss_feeds,
    is_active, sort_order
) VALUES (
    'creator',
    'Creator Tier',
    'Coming soon - premium tier for power users',
    500,          -- TBD
    NULL,         -- TBD
    120,          -- TBD
    730,          -- TBD (2 years)
    TRUE, TRUE, TRUE, TRUE,
    FALSE, 3      -- Inactive until future release
);
```

---

## Schema Modifications

### `podcasts` Table - Add `read_only` Field

**Purpose**: Mark podcasts as read-only when user downgrades below max podcasts limit

**Migration**:
```sql
ALTER TABLE podcasts ADD COLUMN read_only BOOLEAN DEFAULT FALSE;

CREATE INDEX idx_podcasts_read_only ON podcasts(read_only) WHERE read_only = TRUE;

COMMENT ON COLUMN podcasts.read_only IS 'True if podcast is read-only due to tier downgrade. User can view/play but not edit/generate.';
```

**Behavior**:
- `read_only = FALSE` (default): Full access (view, edit, generate episodes)
- `read_only = TRUE`: Read-only access (view, play episodes, NO edit/generate)

**Set by**: DowngradeService when user downgrades from Pro to Free

**Selection Criteria** (when marking read-only):
1. User's total podcasts exceeds Free tier `max_podcasts` limit
2. Select excess podcasts by:
   - **Option A**: Oldest podcasts (by `created_at`)
   - **Option B**: Least recently generated (by last episode `created_at`)
   - **Recommended**: Option A (oldest) for simplicity

**Example**:
```sql
-- User has 5 podcasts, Free tier limit is 3
-- Mark 2 oldest podcasts as read-only

WITH user_podcasts AS (
    SELECT id, created_at,
           ROW_NUMBER() OVER (ORDER BY created_at ASC) AS podcast_age_rank
    FROM podcasts
    WHERE user_id = $1
),
excess_podcasts AS (
    SELECT id
    FROM user_podcasts
    WHERE podcast_age_rank > $2  -- Free tier max_podcasts = 3
)
UPDATE podcasts
SET read_only = TRUE
WHERE id IN (SELECT id FROM excess_podcasts);
```

---

## Relationships

### Tier Determination (Derived, No FK)

**Logic**: User tier is derived from active subscription, not stored as foreign key

```
users (id)
  ↓ (no FK)
subscriptions (user_id, tier, status, current_period_end)  [F047 table]
  ↓ (tier name reference)
tier_configurations (tier_name)
```

**Query Pattern**:
```python
# Get user's tier configuration
def get_user_tier_config(user_id: int) -> TierConfiguration:
    # Step 1: Find active subscription
    subscription = db.query(Subscription).filter(
        Subscription.user_id == user_id,
        Subscription.status == "active",
        Subscription.current_period_end > datetime.utcnow()
    ).first()

    # Step 2: Get tier name (default to 'free')
    tier_name = subscription.tier if subscription else "free"

    # Step 3: Fetch tier configuration
    tier_config = db.query(TierConfiguration).filter(
        TierConfiguration.tier_name == tier_name
    ).first()

    return tier_config
```

**Why No FK?**
- User tier changes via subscription events (from F047)
- No direct FK from users → tier_configurations avoids sync issues
- Derived tier is always consistent with subscription state

---

## Indexes

### Existing Indexes (No Changes)
- `users` table: Already indexed by id (primary key)
- `subscriptions` table: Already indexed by user_id, status (from F047)
- `podcasts` table: Already indexed by user_id

### New Indexes

**`tier_configurations`**:
- `idx_tier_configurations_tier_name` - Tier lookup by name (used in feature gate checks)
- `idx_tier_configurations_is_active` - Filter active tiers on pricing page

**`podcasts`**:
- `idx_podcasts_read_only` - Partial index for read-only podcasts (used in downgrade queries)

---

## Data Flow Diagrams

### Tier Determination Flow

```
┌─────────────────────────────────────────────────────────────┐
│ User makes API request (e.g., GET /api/v1/podcasts)         │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│ Backend: Extract user_id from JWT token                     │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│ TierService.get_user_tier(user_id)                          │
│   1. Query subscriptions WHERE user_id = X AND active       │
│   2. If found → tier_name = subscription.tier (e.g., "pro") │
│   3. If not found → tier_name = "free" (default)            │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│ TierService.get_tier_config(tier_name)                      │
│   Query tier_configurations WHERE tier_name = "pro"         │
│   Return: {monthly_minutes_quota: 240,                      │
│            max_podcasts: NULL,                               │
│            can_publish_publicly: TRUE, ...}                  │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│ Cache tier_config in request context (avoid repeated DB)    │
│ Return tier_config to calling service                       │
└─────────────────────────────────────────────────────────────┘
```

### Downgrade Side Effects Flow

```
┌─────────────────────────────────────────────────────────────┐
│ Webhook: customer.subscription.deleted (from Stripe/F047)   │
│ Event data: {user_id: 123, subscription_id: "sub_xxx"}      │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│ DowngradeService.handle_downgrade(user_id)                  │
│   1. Get new tier config (Free)                             │
│   2. Execute side effects                                   │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│ Side Effect 1: Unpublish Episodes                           │
│ UPDATE episodes                                              │
│ SET is_public = FALSE                                        │
│ WHERE user_id = 123 AND is_public = TRUE                    │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│ Side Effect 2: Mark Excess Podcasts Read-Only               │
│ User has: 5 podcasts                                         │
│ Free tier limit: max_podcasts = 3                            │
│ Excess: 5 - 3 = 2 podcasts                                   │
│                                                              │
│ SELECT id FROM podcasts WHERE user_id = 123                 │
│ ORDER BY created_at ASC LIMIT 2                             │
│                                                              │
│ UPDATE podcasts SET read_only = TRUE                         │
│ WHERE id IN (oldest 2 podcasts)                             │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│ Log downgrade event to audit_log (future)                   │
│ Send email notification to user (future)                    │
└─────────────────────────────────────────────────────────────┘
```

---

## Migration Script

**File**: `backend/alembic/versions/2025_11_18_1400_f048_tier_configurations.py`

```python
"""F048: Add tier_configurations table and podcasts.read_only

Revision ID: f048_tier_config
Revises: f047_stripe_integration  # Previous migration
Create Date: 2025-11-18 14:00:00

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'f048_tier_config'
down_revision = 'f047_stripe_integration'
branch_labels = None
depends_on = None


def upgrade():
    # Create tier_configurations table
    op.create_table(
        'tier_configurations',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('tier_name', sa.String(length=50), nullable=False),
        sa.Column('display_name', sa.String(length=100), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),

        # Quota Limits
        sa.Column('monthly_minutes_quota', sa.Integer(), nullable=False),
        sa.Column('max_podcasts', sa.Integer(), nullable=True),
        sa.Column('max_episode_duration_minutes', sa.Integer(), nullable=False),
        sa.Column('retention_days', sa.Integer(), nullable=False),

        # Feature Gates
        sa.Column('can_publish_publicly', sa.Boolean(), server_default='false'),
        sa.Column('has_analytics', sa.Boolean(), server_default='false'),
        sa.Column('has_youtube_integration', sa.Boolean(), server_default='false'),
        sa.Column('has_rss_feeds', sa.Boolean(), server_default='false'),

        # Metadata
        sa.Column('is_active', sa.Boolean(), server_default='true'),
        sa.Column('sort_order', sa.Integer(), server_default='0'),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP')),

        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('tier_name')
    )

    # Create indexes
    op.create_index(
        'idx_tier_configurations_tier_name',
        'tier_configurations',
        ['tier_name']
    )
    op.create_index(
        'idx_tier_configurations_is_active',
        'tier_configurations',
        ['is_active'],
        postgresql_where=sa.text('is_active = true')
    )

    # Add read_only column to podcasts table
    op.add_column('podcasts', sa.Column('read_only', sa.Boolean(), server_default='false'))
    op.create_index(
        'idx_podcasts_read_only',
        'podcasts',
        ['read_only'],
        postgresql_where=sa.text('read_only = true')
    )

    # Seed tier configurations
    op.execute("""
        INSERT INTO tier_configurations (
            tier_name, display_name, description,
            monthly_minutes_quota, max_podcasts, max_episode_duration_minutes, retention_days,
            can_publish_publicly, has_analytics, has_youtube_integration, has_rss_feeds,
            is_active, sort_order
        ) VALUES
        (
            'free',
            'Free Tier',
            'Perfect for trying out PodForger with limited monthly minutes',
            30, 3, 15, 60,
            FALSE, FALSE, FALSE, FALSE,
            TRUE, 1
        ),
        (
            'pro',
            'Pro Tier',
            'Full access with generous monthly minutes and all premium features',
            240, NULL, 60, 365,
            TRUE, TRUE, TRUE, TRUE,
            TRUE, 2
        ),
        (
            'creator',
            'Creator Tier',
            'Coming soon - premium tier for power users',
            500, NULL, 120, 730,
            TRUE, TRUE, TRUE, TRUE,
            FALSE, 3
        );
    """)


def downgrade():
    # Remove indexes
    op.drop_index('idx_podcasts_read_only', table_name='podcasts')
    op.drop_index('idx_tier_configurations_is_active', table_name='tier_configurations')
    op.drop_index('idx_tier_configurations_tier_name', table_name='tier_configurations')

    # Remove read_only column from podcasts
    op.drop_column('podcasts', 'read_only')

    # Drop tier_configurations table
    op.drop_table('tier_configurations')
```

---

## SQLAlchemy ORM Model

**File**: `backend/app/models/tier_configuration.py`

```python
from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime
from sqlalchemy.sql import func
from backend.app.models.base import Base


class TierConfiguration(Base):
    """Tier feature limits and capabilities"""
    __tablename__ = "tier_configurations"

    id = Column(Integer, primary_key=True, index=True)
    tier_name = Column(String(50), nullable=False, unique=True, index=True)
    display_name = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)

    # Quota Limits
    monthly_minutes_quota = Column(Integer, nullable=False)
    max_podcasts = Column(Integer, nullable=True)  # NULL = unlimited
    max_episode_duration_minutes = Column(Integer, nullable=False)
    retention_days = Column(Integer, nullable=False)

    # Feature Gates
    can_publish_publicly = Column(Boolean, default=False)
    has_analytics = Column(Boolean, default=False)
    has_youtube_integration = Column(Boolean, default=False)
    has_rss_feeds = Column(Boolean, default=False)

    # Metadata
    is_active = Column(Boolean, default=True, index=True)
    sort_order = Column(Integer, default=0)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    def __repr__(self):
        return f"<TierConfiguration(tier_name='{self.tier_name}', monthly_minutes={self.monthly_minutes_quota})>"
```

**Update**: `backend/app/models/podcast.py`

```python
# Add to existing Podcast model
class Podcast(Base):
    __tablename__ = "podcasts"

    # ... existing fields ...

    # F048: Tier enforcement
    read_only = Column(Boolean, default=False, index=True)
    # If True: User can view/play but not edit/generate (due to tier downgrade)
```

---

## Validation Rules

### Application-Level Validation

**TierConfiguration Creation/Update**:
```python
from pydantic import BaseModel, Field, validator

class TierConfigurationCreate(BaseModel):
    tier_name: str = Field(..., min_length=2, max_length=50)
    display_name: str = Field(..., min_length=2, max_length=100)
    description: str | None = None

    monthly_minutes_quota: int = Field(..., gt=0, description="Must be > 0")
    max_podcasts: int | None = Field(None, ge=1, description="NULL = unlimited, else >= 1")
    max_episode_duration_minutes: int = Field(..., gt=0, description="Must be > 0")
    retention_days: int = Field(..., gt=0, description="Must be > 0")

    can_publish_publicly: bool = False
    has_analytics: bool = False
    has_youtube_integration: bool = False
    has_rss_feeds: bool = False

    is_active: bool = True
    sort_order: int = Field(default=0, ge=0)

    @validator('tier_name')
    def tier_name_must_be_lowercase(cls, v):
        if v != v.lower():
            raise ValueError('tier_name must be lowercase')
        if v not in ['free', 'pro', 'creator', 'enterprise', 'business']:
            raise ValueError('tier_name must be a valid tier identifier')
        return v
```

---

## Testing Strategy

### Unit Tests

**File**: `backend/tests/unit/models/test_tier_configuration.py`

```python
import pytest
from backend.app.models.tier_configuration import TierConfiguration

def test_tier_configuration_creation():
    """Test creating a tier configuration"""
    tier = TierConfiguration(
        tier_name="free",
        display_name="Free Tier",
        monthly_minutes_quota=30,
        max_podcasts=3,
        max_episode_duration_minutes=15,
        retention_days=60
    )
    assert tier.tier_name == "free"
    assert tier.monthly_minutes_quota == 30
    assert tier.can_publish_publicly is False  # Default

def test_tier_configuration_unlimited_podcasts():
    """Test tier with unlimited podcasts (NULL max_podcasts)"""
    tier = TierConfiguration(
        tier_name="pro",
        display_name="Pro Tier",
        monthly_minutes_quota=240,
        max_podcasts=None,  # Unlimited
        max_episode_duration_minutes=60,
        retention_days=365
    )
    assert tier.max_podcasts is None  # Unlimited
```

### Integration Tests

**File**: `backend/tests/integration/test_tier_determination.py`

```python
import pytest
from backend.app.services.tier_service import get_user_tier_config

def test_tier_determination_with_active_pro_subscription(db_session, user_factory, subscription_factory):
    """Test tier determination for user with active Pro subscription"""
    user = user_factory()
    subscription_factory(
        user_id=user.id,
        tier="pro",
        status="active",
        current_period_end="2025-12-31"  # Active
    )

    tier_config = get_user_tier_config(user.id)
    assert tier_config.tier_name == "pro"
    assert tier_config.monthly_minutes_quota == 240
    assert tier_config.can_publish_publicly is True

def test_tier_determination_no_subscription_defaults_to_free(db_session, user_factory):
    """Test tier determination for user with no subscription"""
    user = user_factory()

    tier_config = get_user_tier_config(user.id)
    assert tier_config.tier_name == "free"
    assert tier_config.monthly_minutes_quota == 30
    assert tier_config.can_publish_publicly is False
```

---

## Performance Considerations

### Query Optimization

**Tier Determination Query** (expected frequency: every API request):
```python
# Optimized query with early exit
def get_user_tier(user_id: int) -> str:
    # Single query with index on (user_id, status, current_period_end)
    subscription = db.query(Subscription.tier).filter(
        Subscription.user_id == user_id,
        Subscription.status == "active",
        Subscription.current_period_end > datetime.utcnow()
    ).first()

    return subscription.tier if subscription else "free"
```

**Expected Performance**:
- Query time: <5ms (with proper indexes)
- Cache hit rate: >90% (tier cached in request context)

### Caching Strategy

**Request-Level Cache** (avoid repeated DB queries per request):
```python
from functools import lru_cache

@lru_cache(maxsize=128)
def get_tier_config_cached(tier_name: str) -> TierConfiguration:
    """Cache tier config for request lifecycle"""
    return db.query(TierConfiguration).filter(
        TierConfiguration.tier_name == tier_name
    ).first()
```

**Cache Invalidation**:
- Invalidate on subscription webhook events (F047)
- TTL: Request lifecycle (cleared after response)

---

## Documentation Updates

### `docs/db_datamodel.md` Updates (REQUIRED - Same Commit)

**Add to table list**:
```markdown
## Table List (19 tables total)  <!-- Updated from 18 -->

### User & Authentication (3 tables)
- users
- user_roles
- user_preferences

### Billing & Monetization (7 tables)  <!-- Updated from 6 -->
- subscription_plans (F047)
- subscriptions (F047)
- payment_methods (F047)
- invoices (F047)
- usage_records (F047)
- stripe_webhook_events (F047)
- **tier_configurations (F048)** ← NEW

...
```

**Add new table documentation**:
```markdown
### tier_configurations

**Purpose**: Feature limits and capabilities for each subscription tier

**Fields**:
- id (SERIAL PRIMARY KEY)
- tier_name (VARCHAR(50) UNIQUE NOT NULL) - 'free', 'pro', 'creator'
- display_name (VARCHAR(100) NOT NULL) - Marketing name
- description (TEXT) - Tier description
- monthly_minutes_quota (INTEGER NOT NULL) - Monthly audio generation limit
- max_podcasts (INTEGER NULL) - Max podcasts (NULL = unlimited)
- max_episode_duration_minutes (INTEGER NOT NULL) - Max episode length
- retention_days (INTEGER NOT NULL) - Episode retention period
- can_publish_publicly (BOOLEAN DEFAULT FALSE) - Public library access
- has_analytics (BOOLEAN DEFAULT FALSE) - Analytics dashboard
- has_youtube_integration (BOOLEAN DEFAULT FALSE) - YouTube auto-upload
- has_rss_feeds (BOOLEAN DEFAULT FALSE) - RSS feed generation
- is_active (BOOLEAN DEFAULT TRUE) - Enable/disable tier
- sort_order (INTEGER DEFAULT 0) - Display order on pricing page
- created_at, updated_at (TIMESTAMP)

**Indexes**:
- idx_tier_configurations_tier_name (tier_name)
- idx_tier_configurations_is_active (is_active WHERE is_active = TRUE)

**References**: None (referenced by subscriptions.tier via tier_name)

**Referenced By**: subscriptions.tier (via tier_name, no FK)
```

**Update podcasts table**:
```markdown
### podcasts

**Fields**:
... (existing fields) ...
- **read_only (BOOLEAN DEFAULT FALSE)** ← NEW (F048)
  If TRUE: User can view/play but not edit/generate (tier downgrade)

**Indexes**:
... (existing indexes) ...
- **idx_podcasts_read_only (read_only WHERE read_only = TRUE)** ← NEW (F048)
```

---

**Document Version**: 1.0
**Last Updated**: 2025-11-18
**Status**: Ready for Implementation
**Next**: Backend design document
