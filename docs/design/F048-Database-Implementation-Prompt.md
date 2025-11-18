# F048-Database-Implementation-Prompt

**Task**: Implement database schema for F048: Subscription Tier Implementation
**Component**: Database (Alembic Migration, SQLAlchemy Models)
**Agent Type**: Implementation Agent
**Workflow**: Workflow A (Full Pipeline) - Phase 2: Implementation

---

## Context

You are implementing the database layer for F048: Subscription Tier Implementation. This feature adds a tier system (Free, Pro, Creator) with configurable quota limits and feature gates.

**Design Documents**:
- Read `docs/design/DD-F048-Overview.md` for business requirements
- Read `docs/design/DD-F048-Database.md` for detailed database specifications
- Read `docs/db_datamodel.md` for existing schema (18 tables)

**Dependencies**:
- F047 (Stripe Integration) is complete - `subscriptions` table exists

---

## Your Task

Implement the database schema changes specified in DD-F048-Database.md using TDD (Test-Driven Development).

### TDD Workflow (RED-GREEN-REFACTOR)

#### 🔴 RED: Write Failing Tests First

1. **Create migration test file**: `backend/tests/test_f048_tier_configuration_migration.py`
2. **Write tests for**:
   - Migration upgrade creates `tier_configurations` table
   - Migration upgrade adds `read_only` column to `podcasts`
   - Migration upgrade inserts seed data (3 tiers)
   - Migration downgrade removes table and column
   - All constraints and indexes are created

#### 🟢 GREEN: Minimal Implementation

1. **Create Alembic migration**:
   ```bash
   cd backend
   alembic revision -m "f048_add_tier_configurations_table"
   ```

2. **Implement migration** in `backend/alembic/versions/{timestamp}_f048_add_tier_configurations_table.py`:
   - Create `tier_configurations` table with all 18 columns (see DD-F048-Database.md)
   - Add `read_only` column to `podcasts` table (BOOLEAN DEFAULT FALSE)
   - Insert seed data for 3 tiers (Free, Pro, Creator)
   - Create indexes:
     - `tier_configurations.tier_name` (UNIQUE)
     - `tier_configurations.is_active`

3. **Create/Update SQLAlchemy models**:
   - Create `backend/app/models/tier_configuration.py`
   - Update `backend/app/models/podcast.py` (add `read_only` field)

4. **Run tests** - they should pass ✅

#### 🔵 REFACTOR: Optimize and Clean

1. **Add Pydantic schemas** in `backend/app/schemas/tier.py`
2. **Add database indexes** for query performance
3. **Validate constraints** (CHECK constraints for quotas)
4. **Update documentation**: `docs/db_datamodel.md`

---

## Detailed Implementation Steps

### Step 1: Write Migration Tests (RED)

**File**: `backend/tests/test_f048_tier_configuration_migration.py`

```python
import pytest
from sqlalchemy import inspect, text
from backend.app.core.database import engine

@pytest.mark.asyncio
async def test_migration_creates_tier_configurations_table():
    """Test that migration creates tier_configurations table."""
    # Run migration
    # ... migration code ...

    # Verify table exists
    inspector = inspect(engine)
    tables = inspector.get_table_names()
    assert "tier_configurations" in tables

    # Verify columns
    columns = {col["name"] for col in inspector.get_columns("tier_configurations")}
    expected_columns = {
        "id", "tier_name", "display_name", "description",
        "monthly_minutes_quota", "max_podcasts", "max_episode_duration_minutes",
        "retention_days", "can_publish_publicly", "has_analytics",
        "has_youtube_integration", "has_rss_feeds", "is_active",
        "sort_order", "created_at", "updated_at"
    }
    assert expected_columns.issubset(columns)

@pytest.mark.asyncio
async def test_migration_adds_read_only_to_podcasts():
    """Test that migration adds read_only column to podcasts."""
    inspector = inspect(engine)
    columns = {col["name"] for col in inspector.get_columns("podcasts")}
    assert "read_only" in columns

@pytest.mark.asyncio
async def test_migration_inserts_seed_data():
    """Test that migration inserts 3 tiers."""
    async with engine.begin() as conn:
        result = await conn.execute(
            text("SELECT COUNT(*) FROM tier_configurations")
        )
        count = result.scalar()
        assert count == 3  # Free, Pro, Creator

        # Verify Free tier
        result = await conn.execute(
            text("SELECT * FROM tier_configurations WHERE tier_name = 'free'")
        )
        free_tier = result.first()
        assert free_tier is not None
        assert free_tier.monthly_minutes_quota == 30
        assert free_tier.max_podcasts == 3
        assert free_tier.can_publish_publicly is False

@pytest.mark.asyncio
async def test_migration_creates_indexes():
    """Test that migration creates required indexes."""
    inspector = inspect(engine)
    indexes = inspector.get_indexes("tier_configurations")
    index_names = {idx["name"] for idx in indexes}

    assert "tier_configurations_tier_name_unique" in index_names or any(
        idx["unique"] and "tier_name" in idx["column_names"]
        for idx in indexes
    )
```

**Run tests** - they should FAIL ❌ (table doesn't exist yet)

---

### Step 2: Create Alembic Migration (GREEN)

**File**: `backend/alembic/versions/{timestamp}_f048_add_tier_configurations_table.py`

```python
"""f048_add_tier_configurations_table

Revision ID: {auto_generated_id}
Revises: {previous_migration_id}
Create Date: 2025-11-18

Add tier_configurations table and read_only to podcasts for F048.
"""
from alembic import op
import sqlalchemy as sa
from datetime import datetime

# revision identifiers, used by Alembic.
revision = '{auto_generated_id}'
down_revision = '{previous_migration_id}'  # Last migration in backend/alembic/versions/
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create tier_configurations table
    op.create_table(
        'tier_configurations',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('tier_name', sa.String(length=50), nullable=False),
        sa.Column('display_name', sa.String(length=100), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),

        # Quota Limits
        sa.Column('monthly_minutes_quota', sa.Integer(), nullable=False),
        sa.Column('max_podcasts', sa.Integer(), nullable=True),
        sa.Column('max_episode_duration_minutes', sa.Integer(), nullable=False),
        sa.Column('retention_days', sa.Integer(), nullable=False),

        # Feature Gates
        sa.Column('can_publish_publicly', sa.Boolean(), server_default='false', nullable=False),
        sa.Column('has_analytics', sa.Boolean(), server_default='false', nullable=False),
        sa.Column('has_youtube_integration', sa.Boolean(), server_default='false', nullable=False),
        sa.Column('has_rss_feeds', sa.Boolean(), server_default='false', nullable=False),

        # Metadata
        sa.Column('is_active', sa.Boolean(), server_default='true', nullable=False),
        sa.Column('sort_order', sa.Integer(), server_default='0', nullable=False),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),

        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('tier_name', name='tier_configurations_tier_name_unique')
    )

    # Create indexes
    op.create_index('tier_configurations_is_active_idx', 'tier_configurations', ['is_active'])
    op.create_index('tier_configurations_sort_order_idx', 'tier_configurations', ['sort_order'])

    # Add read_only column to podcasts
    op.add_column('podcasts', sa.Column('read_only', sa.Boolean(), server_default='false', nullable=False))

    # Insert seed data
    op.execute("""
        INSERT INTO tier_configurations (
            tier_name, display_name, description,
            monthly_minutes_quota, max_podcasts, max_episode_duration_minutes, retention_days,
            can_publish_publicly, has_analytics, has_youtube_integration, has_rss_feeds,
            is_active, sort_order
        ) VALUES
        (
            'free', 'Free Tier',
            'Perfect for trying out PodForger with limited monthly minutes',
            30, 3, 15, 60,
            false, false, false, false,
            true, 1
        ),
        (
            'pro', 'Pro Tier',
            'Full access with generous monthly minutes and all premium features',
            240, NULL, 60, 365,
            true, true, true, true,
            true, 2
        ),
        (
            'creator', 'Creator Tier',
            'Enterprise-grade features for professional podcast creators (Coming Soon)',
            1000, NULL, 120, 730,
            true, true, true, true,
            false, 3
        )
    """)


def downgrade() -> None:
    # Remove read_only column from podcasts
    op.drop_column('podcasts', 'read_only')

    # Drop indexes
    op.drop_index('tier_configurations_sort_order_idx', table_name='tier_configurations')
    op.drop_index('tier_configurations_is_active_idx', table_name='tier_configurations')

    # Drop tier_configurations table
    op.drop_table('tier_configurations')
```

---

### Step 3: Create SQLAlchemy Models (GREEN)

**File**: `backend/app/models/tier_configuration.py`

```python
from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime
from sqlalchemy.sql import func
from backend.app.core.database import Base


class TierConfiguration(Base):
    """
    Tier configuration model.

    Stores quota limits and feature gates for each subscription tier.
    """

    __tablename__ = "tier_configurations"

    id = Column(Integer, primary_key=True, autoincrement=True)
    tier_name = Column(String(50), nullable=False, unique=True, index=True)
    display_name = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)

    # Quota Limits
    monthly_minutes_quota = Column(Integer, nullable=False)
    max_podcasts = Column(Integer, nullable=True)  # NULL = unlimited
    max_episode_duration_minutes = Column(Integer, nullable=False)
    retention_days = Column(Integer, nullable=False)

    # Feature Gates
    can_publish_publicly = Column(Boolean, default=False, nullable=False)
    has_analytics = Column(Boolean, default=False, nullable=False)
    has_youtube_integration = Column(Boolean, default=False, nullable=False)
    has_rss_feeds = Column(Boolean, default=False, nullable=False)

    # Metadata
    is_active = Column(Boolean, default=True, nullable=False, index=True)
    sort_order = Column(Integer, default=0, nullable=False, index=True)
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)

    def __repr__(self):
        return f"<TierConfiguration(tier_name='{self.tier_name}', display_name='{self.display_name}')>"
```

**File**: Update `backend/app/models/podcast.py`

```python
# Add to existing Podcast model

class Podcast(Base):
    __tablename__ = "podcasts"

    # ... existing columns ...

    # F048: Read-only flag for downgraded users
    read_only = Column(Boolean, default=False, nullable=False)
    """
    Read-only flag set when user downgrades and exceeds tier limits.
    When True:
    - User can view podcast and episodes
    - User CANNOT edit podcast or generate new episodes
    - Public podcasts are auto-unpublished
    """

    # ... rest of model ...
```

---

### Step 4: Create Pydantic Schemas (REFACTOR)

**File**: `backend/app/schemas/tier.py`

```python
from pydantic import BaseModel, Field, validator
from typing import Optional
from datetime import datetime


class TierConfigurationBase(BaseModel):
    """Base tier configuration schema."""

    tier_name: str = Field(..., min_length=1, max_length=50)
    display_name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None
    monthly_minutes_quota: int = Field(..., ge=0)
    max_podcasts: Optional[int] = Field(None, ge=0)
    max_episode_duration_minutes: int = Field(..., ge=1)
    retention_days: int = Field(..., ge=1)
    can_publish_publicly: bool = False
    has_analytics: bool = False
    has_youtube_integration: bool = False
    has_rss_feeds: bool = False
    is_active: bool = True
    sort_order: int = 0

    @validator("tier_name")
    def tier_name_lowercase(cls, v):
        """Ensure tier name is lowercase."""
        return v.lower()


class TierConfigurationCreate(TierConfigurationBase):
    """Schema for creating tier configuration."""
    pass


class TierConfigurationUpdate(TierConfigurationBase):
    """Schema for updating tier configuration."""

    tier_name: Optional[str] = None
    display_name: Optional[str] = None
    monthly_minutes_quota: Optional[int] = None
    max_episode_duration_minutes: Optional[int] = None
    retention_days: Optional[int] = None


class TierConfiguration(TierConfigurationBase):
    """Schema for tier configuration response."""

    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
```

---

### Step 5: Update db_datamodel.md (DOCUMENTATION)

**File**: `docs/db_datamodel.md`

Update the document header:
```markdown
# PodForger Database Data Model

**Last Updated**: 2025-11-18
**Schema Version**: F048 (Tier Configurations)
**Total Tables**: 19 (was 18)
```

Add new table entry:

```markdown
### 19. tier_configurations

Stores subscription tier configurations with quota limits and feature gates.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | SERIAL | PRIMARY KEY | Auto-incrementing ID |
| tier_name | VARCHAR(50) | NOT NULL, UNIQUE | Tier identifier (free, pro, creator) |
| display_name | VARCHAR(100) | NOT NULL | Human-readable tier name |
| description | TEXT | NULL | Tier description for marketing |
| monthly_minutes_quota | INTEGER | NOT NULL | Monthly audio generation minutes |
| max_podcasts | INTEGER | NULL | Max podcasts (NULL = unlimited) |
| max_episode_duration_minutes | INTEGER | NOT NULL | Max single episode duration |
| retention_days | INTEGER | NOT NULL | Audio retention period |
| can_publish_publicly | BOOLEAN | DEFAULT FALSE | Feature gate: Public publishing |
| has_analytics | BOOLEAN | DEFAULT FALSE | Feature gate: Analytics |
| has_youtube_integration | BOOLEAN | DEFAULT FALSE | Feature gate: YouTube |
| has_rss_feeds | BOOLEAN | DEFAULT FALSE | Feature gate: RSS feeds |
| is_active | BOOLEAN | DEFAULT TRUE | Tier is active |
| sort_order | INTEGER | DEFAULT 0 | Display order |
| created_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | Creation timestamp |
| updated_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | Last update timestamp |

**Indexes**:
- UNIQUE on `tier_name`
- INDEX on `is_active`
- INDEX on `sort_order`

**Seed Data**: 3 tiers (free, pro, creator)
```

Update podcasts table:

```markdown
### 7. podcasts

... existing columns ...

| read_only | BOOLEAN | DEFAULT FALSE | Podcast is read-only (downgrade side effect) |
```

---

## Validation Checklist

Before marking this task complete, verify:

### Database Structure
- [ ] `tier_configurations` table created with all 18 columns
- [ ] `podcasts.read_only` column added (BOOLEAN DEFAULT FALSE)
- [ ] Unique constraint on `tier_configurations.tier_name`
- [ ] Indexes created on `is_active` and `sort_order`
- [ ] Primary key auto-increment works

### Seed Data
- [ ] 3 tiers inserted (free, pro, creator)
- [ ] Free tier: 30 min/month, max 3 podcasts, 15 min/episode
- [ ] Pro tier: 240 min/month, unlimited podcasts, 60 min/episode
- [ ] Creator tier: Placeholder (is_active = FALSE)
- [ ] Free tier: All feature gates = FALSE
- [ ] Pro tier: All feature gates = TRUE

### SQLAlchemy Models
- [ ] `TierConfiguration` model created
- [ ] `Podcast` model updated with `read_only` field
- [ ] All relationships defined
- [ ] `__repr__` methods implemented

### Pydantic Schemas
- [ ] `TierConfigurationBase` schema created
- [ ] `TierConfigurationCreate` schema created
- [ ] `TierConfiguration` (response) schema created
- [ ] Validators implemented (tier_name lowercase)

### Migration
- [ ] Migration upgrade() works without errors
- [ ] Migration downgrade() works without errors
- [ ] Migration is idempotent (can run multiple times safely)

### Tests
- [ ] All migration tests pass (100% coverage)
- [ ] Test: Table creation
- [ ] Test: Seed data insertion
- [ ] Test: Index creation
- [ ] Test: Migration rollback

### Documentation
- [ ] `docs/db_datamodel.md` updated with new table
- [ ] Table count updated in header (18 → 19)
- [ ] `podcasts` table updated with `read_only` field
- [ ] Migration documented in db_datamodel.md

---

## Error Handling

### Common Errors

**Error**: "relation 'tier_configurations' already exists"
- **Cause**: Migration already ran
- **Fix**: Run `alembic downgrade -1` then retry

**Error**: "column 'read_only' already exists in podcasts"
- **Cause**: Migration already applied
- **Fix**: Run `alembic downgrade -1` then retry

**Error**: "unique constraint violation on tier_name"
- **Cause**: Seed data already exists
- **Fix**: Check if migration already ran, or use INSERT ... ON CONFLICT DO NOTHING

---

## Completion Criteria

This task is complete when:

1. ✅ All tests pass (migration tests + seed data tests)
2. ✅ Migration runs successfully: `alembic upgrade head`
3. ✅ Migration rollback works: `alembic downgrade -1`
4. ✅ SQLAlchemy models created and tested
5. ✅ Pydantic schemas created with validation
6. ✅ `docs/db_datamodel.md` updated
7. ✅ Code review passes (next phase)

---

## Next Steps

After implementation:
1. Run backend code review agent (F048-Database-Code-Review-Prompt.md)
2. If issues found, run code fix agent (F048-Database-Code-Fix-Prompt.md)
3. Proceed to backend implementation (F048-Backend-Implementation-Prompt.md)

---

**Agent**: Follow TDD strictly - RED → GREEN → REFACTOR
**Quality**: 80%+ test coverage required
**Documentation**: Update db_datamodel.md in the SAME commit as migration
