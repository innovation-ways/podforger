# DD-F081: Credit Consumption Priority System

**Feature ID**: F081
**Status**: Draft
**Author**: Claude Code
**Created**: 2025-12-06
**Last Updated**: 2025-12-06

---

## 1. Executive Summary

### 1.1 Problem Statement

The current credit consumption system has a critical bug: **a-la-carte purchased minutes are never consumed**. The balance calculation only sums positive purchase records and ignores consumption, resulting in:

- Users appearing to have more credits than they actually do
- Monthly credits being over-consumed (counted beyond quota)
- A-la-carte balance never decreasing after use
- Incorrect billing and quota enforcement

### 1.2 Business Requirement

Credits must be consumed in this priority order:
1. **Monthly subscription credits FIRST** (use these before touching a-la-carte)
2. **A-la-carte purchased minutes LAST** (preserve as long as possible, FIFO when consumed)

**Example:**
- User has: 240 monthly + 100 a-la-carte
- Generates 60-minute episode
- **Expected**: 180 monthly remaining, 100 a-la-carte (unchanged)
- **Current bug**: 300 a-la-carte appears available (monthly counted negative + a-la-carte never reduced)

### 1.3 Solution Overview

1. Add `consumption_records` table for detailed source tracking
2. Modify `track_consumption()` to allocate consumption to correct sources
3. Fix `get_alacarte_balance()` to deduct a-la-carte consumption
4. Implement FIFO for a-la-carte consumption (oldest purchases first)
5. Support split consumption (one episode using both monthly and a-la-carte)

---

## 2. Current System Analysis

### 2.1 Existing Data Model

**`usage_records` table** (current):
```
| Field | Type | Description |
|-------|------|-------------|
| usage_record_id | INTEGER (PK) | Primary key |
| user_id | INTEGER (FK) | User reference |
| record_type | VARCHAR(20) | 'purchase', 'consumption', 'monthly_quota', 'expired', 'manual_grant' |
| minutes | INTEGER | Positive for grants, negative for consumption |
| expires_at | TIMESTAMP | NULL for monthly, +12 months for purchases |
| episode_id | INTEGER (FK) | For consumption records only |
```

### 2.2 Current Bug Location

**File**: `backend/app/services/usage_service.py`

**`get_alacarte_balance()` (lines 92-119)** - BROKEN:
```python
# Only sums purchases - NEVER deducts consumption!
stmt = select(func.coalesce(func.sum(UsageRecord.minutes), 0)).where(
    UsageRecord.user_id == user_id,
    UsageRecord.record_type.in_(["purchase", "manual_grant"]),
    UsageRecord.minutes > 0  # Only positive = purchases only
)
```

**`track_consumption()` (lines 182-235)** - INCOMPLETE:
```python
# Creates generic consumption record - no source tracking
usage_record = UsageRecord(
    record_type="consumption",
    minutes=-int(minutes),  # Just a negative number, no attribution
)
```

### 2.3 What Documentation Says (db_datamodel.md:1791-1793)

```
Consumption Order (F049 logic):
1. Monthly quota first
2. Oldest a la carte purchases (FIFO)
```

This was specified but never properly implemented.

---

## 3. Technical Design

### 3.1 New Database Table: `consumption_records`

**Purpose**: Track the source of each consumption for audit trail and correct balance calculation.

```sql
CREATE TABLE consumption_records (
    consumption_record_id SERIAL PRIMARY KEY,
    usage_record_id INTEGER NOT NULL REFERENCES usage_records(usage_record_id) ON DELETE CASCADE,
    source_type VARCHAR(20) NOT NULL CHECK (source_type IN ('monthly', 'alacarte')),
    source_usage_record_id INTEGER REFERENCES usage_records(usage_record_id) ON DELETE SET NULL,
    minutes INTEGER NOT NULL CHECK (minutes > 0),
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

-- Indexes
CREATE INDEX idx_consumption_records_usage ON consumption_records(usage_record_id);
CREATE INDEX idx_consumption_records_source ON consumption_records(source_type);
CREATE INDEX idx_consumption_records_source_usage ON consumption_records(source_usage_record_id);

COMMENT ON TABLE consumption_records IS 'Tracks consumption source breakdown (monthly vs a-la-carte) for F081';
COMMENT ON COLUMN consumption_records.usage_record_id IS 'Parent consumption record in usage_records';
COMMENT ON COLUMN consumption_records.source_type IS 'Credit source: monthly (subscription) or alacarte (purchased)';
COMMENT ON COLUMN consumption_records.source_usage_record_id IS 'For alacarte: FK to the purchase record being consumed (FIFO tracking)';
COMMENT ON COLUMN consumption_records.minutes IS 'Positive integer: minutes consumed from this source';
```

### 3.2 Table Relationship Diagram

```
usage_records (parent)
    │
    ├── record_type='purchase' ──────────────────────┐
    │   (positive minutes, expires_at set)           │
    │                                                │
    ├── record_type='monthly_quota'                  │
    │   (positive minutes, expires_at=NULL)          │
    │                                                │
    └── record_type='consumption' ◄──────────────────┼─── consumption_records
        (negative minutes, episode_id set)           │    (source breakdown)
                                                     │
                                            source_usage_record_id
                                            (points to purchase being consumed)
```

### 3.3 Consumption Flow (New)

```
┌─────────────────────────────────────────────────────────────────────┐
│                    track_consumption(user_id, episode_id, 60 min)   │
└─────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────┐
│ Step 1: Calculate monthly remaining                                  │
│   monthly_quota = tier_config.monthly_minutes_quota (e.g., 240)     │
│   monthly_used = SUM(consumption_records WHERE source_type='monthly'│
│                      AND in_billing_period)                          │
│   monthly_remaining = monthly_quota - monthly_used (e.g., 30)       │
└─────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────┐
│ Step 2: Allocate consumption                                         │
│   from_monthly = min(monthly_remaining, requested) = min(30, 60) = 30│
│   from_alacarte = requested - from_monthly = 60 - 30 = 30           │
└─────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────┐
│ Step 3: Create usage_record (parent)                                 │
│   INSERT usage_records (type='consumption', minutes=-60, episode_id) │
│   → Returns usage_record_id = 456                                    │
└─────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────┐
│ Step 4: Create consumption_records (children)                        │
│                                                                      │
│   IF from_monthly > 0:                                               │
│     INSERT consumption_records (                                     │
│       usage_record_id=456, source_type='monthly',                   │
│       source_usage_record_id=NULL, minutes=30                        │
│     )                                                                │
│                                                                      │
│   IF from_alacarte > 0:                                              │
│     -- FIFO: Find oldest non-exhausted purchase                      │
│     -- Consume from it (may need multiple purchases)                 │
│     INSERT consumption_records (                                     │
│       usage_record_id=456, source_type='alacarte',                  │
│       source_usage_record_id=123, minutes=30                         │
│     )                                                                │
└─────────────────────────────────────────────────────────────────────┘
```

### 3.4 FIFO Consumption Logic

When consuming from a-la-carte, we must use the oldest purchases first:

```python
async def _consume_from_alacarte_fifo(
    self,
    user_id: int,
    usage_record_id: int,
    minutes_needed: int
) -> list[ConsumptionRecord]:
    """
    Consume minutes from oldest a-la-carte purchases (FIFO).

    May create multiple consumption_records if one purchase isn't enough.

    Example:
      User has:
        - Purchase A: 50 min (20 already consumed) = 30 remaining
        - Purchase B: 100 min (0 consumed) = 100 remaining
      Needs: 60 minutes

      Result:
        - ConsumptionRecord(source_usage_record_id=A, minutes=30)  # Exhausts A
        - ConsumptionRecord(source_usage_record_id=B, minutes=30)  # Partial from B
    """
    records_created = []
    remaining_to_consume = minutes_needed

    # Get purchases ordered by created_at ASC (oldest first)
    purchases = await self._get_available_purchases_fifo(user_id)

    for purchase in purchases:
        if remaining_to_consume <= 0:
            break

        available = await self._get_purchase_remaining(purchase.usage_record_id)
        if available <= 0:
            continue

        consume_amount = min(available, remaining_to_consume)

        record = ConsumptionRecord(
            usage_record_id=usage_record_id,
            source_type="alacarte",
            source_usage_record_id=purchase.usage_record_id,
            minutes=consume_amount
        )
        self.db.add(record)
        records_created.append(record)

        remaining_to_consume -= consume_amount

    return records_created
```

### 3.5 Balance Calculation (Fixed)

**`get_alacarte_balance()` - NEW LOGIC:**

```python
async def get_alacarte_balance(self, user_id: int) -> int:
    """
    Get user's current a-la-carte minute balance.

    Calculation:
      SUM(purchases + manual_grants) - SUM(consumption_records WHERE source_type='alacarte')

    Returns:
        Net a-la-carte minutes available
    """
    # Sum of all a-la-carte credits (purchases + manual grants)
    credits_stmt = select(
        func.coalesce(func.sum(UsageRecord.minutes), 0)
    ).where(
        UsageRecord.user_id == user_id,
        UsageRecord.record_type.in_(["purchase", "manual_grant"]),
        or_(
            UsageRecord.expires_at.is_(None),
            UsageRecord.expires_at > datetime.utcnow()
        )
    )
    credits_result = await self.db.execute(credits_stmt)
    total_credits = credits_result.scalar_one()

    # Sum of a-la-carte consumption
    consumed_stmt = select(
        func.coalesce(func.sum(ConsumptionRecord.minutes), 0)
    ).join(
        UsageRecord, ConsumptionRecord.usage_record_id == UsageRecord.usage_record_id
    ).where(
        UsageRecord.user_id == user_id,
        ConsumptionRecord.source_type == "alacarte"
    )
    consumed_result = await self.db.execute(consumed_stmt)
    total_consumed = consumed_result.scalar_one()

    return int(total_credits - total_consumed)
```

**`get_monthly_usage()` - NEW LOGIC:**

```python
async def get_monthly_usage(self, user_id: int) -> int:
    """
    Calculate user's monthly audio generation usage.

    Calculation:
      SUM(consumption_records WHERE source_type='monthly' AND in_billing_period)

    Returns:
        Minutes consumed from monthly quota this billing period
    """
    period_start, period_end = await self._get_billing_period(user_id)

    stmt = select(
        func.coalesce(func.sum(ConsumptionRecord.minutes), 0)
    ).join(
        UsageRecord, ConsumptionRecord.usage_record_id == UsageRecord.usage_record_id
    ).where(
        UsageRecord.user_id == user_id,
        ConsumptionRecord.source_type == "monthly",
        UsageRecord.created_at >= period_start,
        UsageRecord.created_at < period_end
    )
    result = await self.db.execute(stmt)
    return int(result.scalar_one())
```

---

## 4. API Changes

### 4.1 No External API Changes

The fix is internal to the backend services. The existing API endpoints return the same response structure:

- `GET /api/v1/quota/check` - No changes
- `GET /api/v1/users/me/usage` - No changes (returns correct values now)
- `GET /api/v1/users/me/usage/history` - No changes

### 4.2 Internal Service Changes

| Service | Method | Change |
|---------|--------|--------|
| `UsageService` | `get_monthly_usage()` | Query consumption_records instead of usage_records |
| `UsageService` | `get_alacarte_balance()` | Subtract a-la-carte consumption from purchases |
| `UsageService` | `track_consumption()` | Create consumption_records with source allocation |
| `UsageService` | `_consume_from_alacarte_fifo()` | NEW: FIFO consumption from purchases |
| `UsageService` | `_get_purchase_remaining()` | NEW: Calculate remaining balance per purchase |
| `QuotaService` | `can_generate_episode()` | Uses fixed UsageService (no direct changes) |

---

## 5. Database Migration

### 5.1 Migration File

**File**: `backend/alembic/versions/2025_12_06_1000_f081_consumption_records.py`

```python
"""F081: Add consumption_records table for credit source tracking

Revision ID: f081_consumption_records
Revises: [previous_revision]
Create Date: 2025-12-06

"""
from alembic import op
import sqlalchemy as sa

revision = 'f081_consumption_records'
down_revision = '[previous_revision]'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create consumption_records table
    op.create_table(
        'consumption_records',
        sa.Column('consumption_record_id', sa.Integer(), nullable=False),
        sa.Column('usage_record_id', sa.Integer(), nullable=False),
        sa.Column('source_type', sa.String(20), nullable=False),
        sa.Column('source_usage_record_id', sa.Integer(), nullable=True),
        sa.Column('minutes', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True),
                  server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('consumption_record_id'),
        sa.ForeignKeyConstraint(['usage_record_id'], ['usage_records.usage_record_id'],
                                ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['source_usage_record_id'], ['usage_records.usage_record_id'],
                                ondelete='SET NULL'),
        sa.CheckConstraint("source_type IN ('monthly', 'alacarte')",
                          name='valid_source_type'),
        sa.CheckConstraint('minutes > 0', name='positive_minutes')
    )

    # Create indexes
    op.create_index('idx_consumption_records_usage', 'consumption_records',
                    ['usage_record_id'])
    op.create_index('idx_consumption_records_source', 'consumption_records',
                    ['source_type'])
    op.create_index('idx_consumption_records_source_usage', 'consumption_records',
                    ['source_usage_record_id'])

    # Add table comment
    op.execute("""
        COMMENT ON TABLE consumption_records IS
        'Tracks consumption source breakdown (monthly vs a-la-carte) for F081'
    """)


def downgrade() -> None:
    op.drop_index('idx_consumption_records_source_usage', 'consumption_records')
    op.drop_index('idx_consumption_records_source', 'consumption_records')
    op.drop_index('idx_consumption_records_usage', 'consumption_records')
    op.drop_table('consumption_records')
```

### 5.2 Historical Data Handling

**Decision**: Ignore historical consumption records.

- Existing `usage_records` with `record_type='consumption'` will NOT have corresponding `consumption_records`
- New consumption after migration will have proper tracking
- Balance calculations will use consumption_records for a-la-carte; old records treated as monthly-only
- This is acceptable because:
  - A-la-carte was never properly consumed anyway (bug)
  - Users may have "extra" a-la-carte minutes from the bug period
  - This self-corrects as they use the system

---

## 6. Model Changes

### 6.1 New Model: ConsumptionRecord

**File**: `backend/app/models/consumption_record.py`

```python
"""ConsumptionRecord model for F081 credit source tracking."""

from sqlalchemy import (
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    func,
)
from sqlalchemy.orm import relationship

from app.core.database import Base


class ConsumptionRecord(Base):
    """
    Tracks the source breakdown of credit consumption.

    Each usage_record with type='consumption' may have 1-2 consumption_records:
    - One for monthly quota usage
    - One or more for a-la-carte usage (FIFO from oldest purchases)

    Attributes:
        consumption_record_id: Primary key
        usage_record_id: FK to parent consumption record
        source_type: 'monthly' or 'alacarte'
        source_usage_record_id: For alacarte, FK to the purchase being consumed
        minutes: Positive integer, amount consumed from this source
        created_at: Timestamp
    """
    __tablename__ = "consumption_records"

    consumption_record_id = Column(Integer, primary_key=True, autoincrement=True)
    usage_record_id = Column(
        Integer,
        ForeignKey("usage_records.usage_record_id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    source_type = Column(
        String(20),
        nullable=False,
        index=True
    )
    source_usage_record_id = Column(
        Integer,
        ForeignKey("usage_records.usage_record_id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )
    minutes = Column(Integer, nullable=False)
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    # Relationships
    usage_record = relationship(
        "UsageRecord",
        foreign_keys=[usage_record_id],
        back_populates="consumption_breakdown"
    )
    source_purchase = relationship(
        "UsageRecord",
        foreign_keys=[source_usage_record_id]
    )

    __table_args__ = (
        CheckConstraint(
            "source_type IN ('monthly', 'alacarte')",
            name="valid_source_type"
        ),
        CheckConstraint(
            "minutes > 0",
            name="positive_minutes"
        ),
    )

    def __repr__(self) -> str:
        return (
            f"<ConsumptionRecord(id={self.consumption_record_id}, "
            f"source={self.source_type}, minutes={self.minutes})>"
        )
```

### 6.2 Update UsageRecord Model

**File**: `backend/app/models/billing.py` (add relationship)

```python
# Add to UsageRecord class:
consumption_breakdown = relationship(
    "ConsumptionRecord",
    foreign_keys="ConsumptionRecord.usage_record_id",
    back_populates="usage_record",
    cascade="all, delete-orphan"
)
```

---

## 7. Test Specifications

### 7.1 Unit Tests

**File**: `backend/tests/unit/services/test_usage_service_f081.py`

| Test Case | Description | Expected |
|-----------|-------------|----------|
| `test_track_consumption_monthly_only` | Consume 60 min with 240 monthly available | 1 consumption_record (source='monthly', minutes=60) |
| `test_track_consumption_alacarte_only` | Consume 60 min with 0 monthly, 100 alacarte | 1 consumption_record (source='alacarte', minutes=60) |
| `test_track_consumption_split` | Consume 60 min with 30 monthly, 100 alacarte | 2 records: monthly=30, alacarte=30 |
| `test_track_consumption_fifo` | Consume 80 min from 2 purchases (50+100) | 2 alacarte records: first=50, second=30 |
| `test_get_alacarte_balance_with_consumption` | 100 purchased, 40 consumed | Returns 60 |
| `test_get_alacarte_balance_no_consumption` | 100 purchased, 0 consumed | Returns 100 |
| `test_get_monthly_usage_with_consumption_records` | 60 min monthly consumption | Returns 60 |
| `test_monthly_used_before_alacarte` | 240 monthly + 100 alacarte, consume 60 | alacarte unchanged at 100 |
| `test_alacarte_used_after_monthly_exhausted` | 30 monthly + 100 alacarte, consume 60 | alacarte = 70 |
| `test_consumption_idempotency` | Call track_consumption twice for same episode | Only 1 record created |
| `test_fifo_respects_expiration` | Oldest purchase expired, second available | Uses second purchase |

**File**: `backend/tests/unit/models/test_consumption_record.py`

| Test Case | Description | Expected |
|-----------|-------------|----------|
| `test_consumption_record_creation` | Create valid record | Record saved with correct fields |
| `test_source_type_constraint` | Create with invalid source_type | Raises IntegrityError |
| `test_minutes_must_be_positive` | Create with minutes=0 or negative | Raises IntegrityError |
| `test_cascade_delete` | Delete parent usage_record | consumption_records deleted |
| `test_source_usage_record_set_null` | Delete source purchase | source_usage_record_id = NULL |

### 7.2 Integration Tests

**File**: `backend/tests/integration/services/test_usage_service_f081.py`

| Test Case | Description | Expected |
|-----------|-------------|----------|
| `test_full_consumption_flow_monthly` | Pro user consumes within monthly quota | Correct balances, records in DB |
| `test_full_consumption_flow_split` | Pro user exceeds monthly, uses alacarte | Split records, correct balances |
| `test_full_consumption_flow_fifo` | User with 3 purchases, consumes 2.5 | FIFO order respected |
| `test_quota_check_with_fixed_balances` | After consumption, quota check returns correct values | `can_generate_episode()` accurate |
| `test_billing_period_boundary` | Consume at end of period, new period starts | Monthly resets, alacarte persists |
| `test_concurrent_consumption` | Two episodes finish simultaneously | No race conditions, correct totals |

**File**: `backend/tests/integration/api/test_quota_api_f081.py`

| Test Case | Description | Expected |
|-----------|-------------|----------|
| `test_usage_endpoint_correct_balances` | GET /users/me/usage after consumption | Correct monthly and alacarte values |
| `test_quota_check_endpoint` | GET /quota/check with split scenario | Correct `will_use_alacarte` flag |

### 7.3 Coverage Requirements

- **Unit test coverage**: >= 90% for modified services
- **Integration test coverage**: >= 80% for consumption flow
- **All edge cases covered**: split consumption, FIFO, expiration, idempotency

---

## 8. Implementation Phases

### Phase 1: Database & Model (Est. 2 hours)
1. Create Alembic migration for `consumption_records` table
2. Create `ConsumptionRecord` model
3. Update `UsageRecord` model with relationship
4. Update `models/__init__.py` exports
5. Run migration and verify table creation

### Phase 2: Service Layer (Est. 4 hours)
1. Implement `_consume_from_alacarte_fifo()` method
2. Implement `_get_purchase_remaining()` helper
3. Modify `track_consumption()` to create consumption_records
4. Fix `get_alacarte_balance()` to deduct consumption
5. Fix `get_monthly_usage()` to use consumption_records

### Phase 3: Unit Tests (Est. 3 hours)
1. Write unit tests for ConsumptionRecord model
2. Write unit tests for modified UsageService methods
3. Write unit tests for edge cases (FIFO, split, expiration)
4. Ensure >= 90% coverage

### Phase 4: Integration Tests (Est. 2 hours)
1. Write integration tests for full consumption flow
2. Write integration tests for API endpoints
3. Write integration tests for concurrent scenarios
4. Ensure >= 80% coverage

### Phase 5: Validation & Documentation (Est. 1 hour)
1. Manual testing with real scenarios
2. Update `docs/db_datamodel.md` with new table
3. Update CHANGELOG

**Total Estimated Time**: 12 hours

---

## 9. Rollback Plan

### 9.1 Database Rollback
```bash
alembic downgrade -1  # Drops consumption_records table
```

### 9.2 Code Rollback
- Revert service changes to use old balance calculations
- Remove ConsumptionRecord model
- Balance calculations will return to buggy behavior (acceptable for emergency rollback)

### 9.3 Data Implications
- Dropping `consumption_records` loses source tracking data
- `usage_records` remain intact (no data loss for consumption totals)
- A-la-carte balances will appear inflated again (known bug state)

---

## 10. Future Enhancements (Out of Scope)

1. **Admin View**: Display consumption source breakdown in admin panel
2. **User History**: Show "from monthly" / "from a-la-carte" in usage history
3. **Reporting**: Generate reports on consumption patterns by source
4. **Alerts**: Notify users when monthly exhausted and switching to a-la-carte

---

## 11. Acceptance Criteria

- [ ] `consumption_records` table created with correct schema
- [ ] Consumption correctly allocates to monthly first, then a-la-carte
- [ ] A-la-carte balance decreases when consumed
- [ ] FIFO order respected for multiple purchases
- [ ] Split consumption creates 2 records (1 monthly + 1 alacarte)
- [ ] Idempotency maintained (one consumption per episode)
- [ ] `get_alacarte_balance()` returns correct value after consumption
- [ ] `get_monthly_usage()` returns correct value using consumption_records
- [ ] Unit test coverage >= 90%
- [ ] Integration test coverage >= 80%
- [ ] All existing tests pass
- [ ] `docs/db_datamodel.md` updated with new table

---

## 12. References

- **Bug Location**: `backend/app/services/usage_service.py:92-119`
- **Existing Tests**: `backend/tests/unit/services/test_usage_service.py`
- **Related Feature**: F049 (original quota implementation)
- **Workflow**: B (Fast Track) - single component, no API changes
