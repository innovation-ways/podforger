# F081 Backend Implementation Prompt

## Context

You are implementing the Credit Consumption Priority System (F081) for PodForger. This fixes a critical bug where a-la-carte purchased minutes are never consumed.

**Design Document**: `docs/design/DD-F081-Credit-Consumption-Priority.md`

Read this document COMPLETELY before starting.

## Bug Summary

**Current Broken Behavior** (`backend/app/services/usage_service.py:92-119`):
- `get_alacarte_balance()` only sums purchases, never deducts consumption
- A-la-carte balance appears constant regardless of usage

**Required Behavior**:
1. Monthly credits used FIRST
2. A-la-carte used ONLY after monthly exhausted
3. A-la-carte follows FIFO (oldest purchases first)
4. Support split consumption (one episode using both sources)

## Implementation Tasks

### Task 1: Create Alembic Migration

**File**: `backend/alembic/versions/2025_12_06_1000_f081_consumption_records.py`

First, find the latest migration revision:
```bash
ls -la backend/alembic/versions/ | tail -5
```

Create migration:

```python
"""F081: Add consumption_records table for credit source tracking

Revision ID: f081_consumption_records
Revises: [FIND_LATEST_REVISION]
Create Date: 2025-12-06
"""
from alembic import op
import sqlalchemy as sa

revision = 'f081_consumption_records'
down_revision = '[REPLACE_WITH_LATEST]'
branch_labels = None
depends_on = None


def upgrade() -> None:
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
                          name='ck_consumption_records_valid_source_type'),
        sa.CheckConstraint('minutes > 0', name='ck_consumption_records_positive_minutes')
    )

    op.create_index('idx_consumption_records_usage', 'consumption_records',
                    ['usage_record_id'])
    op.create_index('idx_consumption_records_source', 'consumption_records',
                    ['source_type'])
    op.create_index('idx_consumption_records_source_usage', 'consumption_records',
                    ['source_usage_record_id'])


def downgrade() -> None:
    op.drop_index('idx_consumption_records_source_usage', 'consumption_records')
    op.drop_index('idx_consumption_records_source', 'consumption_records')
    op.drop_index('idx_consumption_records_usage', 'consumption_records')
    op.drop_table('consumption_records')
```

**Verify migration**:
```bash
cd backend && alembic upgrade head
```

---

### Task 2: Create ConsumptionRecord Model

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
            name="ck_consumption_records_valid_source_type"
        ),
        CheckConstraint(
            "minutes > 0",
            name="ck_consumption_records_positive_minutes"
        ),
    )

    def __repr__(self) -> str:
        return (
            f"<ConsumptionRecord(id={self.consumption_record_id}, "
            f"source={self.source_type}, minutes={self.minutes})>"
        )
```

---

### Task 3: Update UsageRecord Model

**File**: `backend/app/models/billing.py`

Add relationship to `UsageRecord` class (around line 280-290):

```python
# Add this import at top if not present
from sqlalchemy.orm import relationship

# Add this relationship to UsageRecord class:
consumption_breakdown = relationship(
    "ConsumptionRecord",
    foreign_keys="ConsumptionRecord.usage_record_id",
    back_populates="usage_record",
    cascade="all, delete-orphan"
)
```

---

### Task 4: Update models/__init__.py

**File**: `backend/app/models/__init__.py`

Add export for new model:

```python
from app.models.consumption_record import ConsumptionRecord

# Add to __all__ list:
__all__ = [
    # ... existing exports ...
    "ConsumptionRecord",
]
```

---

### Task 5: Modify UsageService

**File**: `backend/app/services/usage_service.py`

This is the main fix. Replace/modify the following methods:

#### 5.1 Add Import

```python
from app.models.consumption_record import ConsumptionRecord
```

#### 5.2 Add Helper Methods

```python
async def _get_billing_period(self, user_id: int) -> tuple[datetime, datetime]:
    """Get user's current billing period (start, end)."""
    tier_name = await self.tier_service.get_user_tier(user_id)

    if tier_name == "free":
        now = datetime.utcnow()
        period_start = datetime(now.year, now.month, 1)
        period_end = (period_start + timedelta(days=32)).replace(day=1)
    else:
        stmt = select(Subscription).where(
            Subscription.user_id == user_id,
            Subscription.status == "active"
        )
        result = await self.db.execute(stmt)
        subscription = result.scalar_one_or_none()

        if not subscription:
            now = datetime.utcnow()
            period_start = datetime(now.year, now.month, 1)
            period_end = (period_start + timedelta(days=32)).replace(day=1)
        else:
            period_start = subscription.current_period_start
            period_end = subscription.current_period_end

    return period_start, period_end


async def _get_monthly_remaining(self, user_id: int) -> int:
    """Get user's remaining monthly minutes for current billing period."""
    tier_config = await self.tier_service.get_user_tier_config(user_id)
    monthly_quota = tier_config.monthly_minutes_quota
    monthly_used = await self.get_monthly_usage(user_id)
    return max(0, monthly_quota - monthly_used)


async def _get_available_purchases_fifo(self, user_id: int) -> list[UsageRecord]:
    """
    Get user's a-la-carte purchases ordered by creation date (oldest first).
    Only returns non-expired purchases.
    """
    stmt = (
        select(UsageRecord)
        .where(
            UsageRecord.user_id == user_id,
            UsageRecord.record_type.in_(["purchase", "manual_grant"]),
            UsageRecord.minutes > 0,
            or_(
                UsageRecord.expires_at.is_(None),
                UsageRecord.expires_at > datetime.utcnow()
            )
        )
        .order_by(UsageRecord.created_at.asc())
    )
    result = await self.db.execute(stmt)
    return list(result.scalars().all())


async def _get_purchase_remaining(self, purchase_usage_record_id: int) -> int:
    """
    Get remaining minutes for a specific purchase.

    Calculation: purchase.minutes - SUM(consumption_records for this purchase)
    """
    # Get original purchase amount
    stmt = select(UsageRecord.minutes).where(
        UsageRecord.usage_record_id == purchase_usage_record_id
    )
    result = await self.db.execute(stmt)
    purchase_amount = result.scalar_one_or_none()

    if purchase_amount is None:
        return 0

    # Get total consumed from this purchase
    consumed_stmt = select(
        func.coalesce(func.sum(ConsumptionRecord.minutes), 0)
    ).where(
        ConsumptionRecord.source_usage_record_id == purchase_usage_record_id
    )
    consumed_result = await self.db.execute(consumed_stmt)
    consumed = consumed_result.scalar_one()

    return max(0, purchase_amount - consumed)


async def _consume_from_alacarte_fifo(
    self,
    user_id: int,
    usage_record_id: int,
    minutes_needed: int
) -> list[ConsumptionRecord]:
    """
    Consume minutes from oldest a-la-carte purchases (FIFO).

    Creates one or more ConsumptionRecord entries, each linked to a specific
    purchase being consumed.

    Args:
        user_id: User ID
        usage_record_id: Parent consumption UsageRecord ID
        minutes_needed: Total minutes to consume from a-la-carte

    Returns:
        List of created ConsumptionRecord objects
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

#### 5.3 Replace get_monthly_usage()

```python
async def get_monthly_usage(self, user_id: int) -> int:
    """
    Calculate user's monthly audio generation usage from consumption_records.

    Args:
        user_id: User ID

    Returns:
        Total minutes consumed from monthly quota this billing period

    Note:
        Uses consumption_records.source_type='monthly' for accurate tracking.
        Falls back to usage_records for legacy consumption (pre-F081).
    """
    period_start, period_end = await self._get_billing_period(user_id)

    # Sum from consumption_records (F081+)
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
    from_consumption_records = result.scalar_one()

    # Also count legacy consumption (usage_records without consumption_records)
    # This handles pre-F081 consumption
    legacy_stmt = select(
        func.coalesce(func.sum(func.abs(UsageRecord.minutes)), 0)
    ).where(
        UsageRecord.user_id == user_id,
        UsageRecord.record_type == "consumption",
        UsageRecord.created_at >= period_start,
        UsageRecord.created_at < period_end,
        ~UsageRecord.usage_record_id.in_(
            select(ConsumptionRecord.usage_record_id).distinct()
        )
    )
    legacy_result = await self.db.execute(legacy_stmt)
    from_legacy = legacy_result.scalar_one()

    return int(from_consumption_records + from_legacy)
```

#### 5.4 Replace get_alacarte_balance()

```python
async def get_alacarte_balance(self, user_id: int) -> int:
    """
    Get user's current a-la-carte minute balance.

    Args:
        user_id: User ID

    Returns:
        Net a-la-carte minutes available (purchases - consumption)

    Note:
        Correctly deducts a-la-carte consumption from purchases.
        Only counts non-expired purchases.
    """
    # Sum of all a-la-carte credits (purchases + manual grants, not expired)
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

    # Sum of a-la-carte consumption (from consumption_records)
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

    return int(max(0, total_credits - total_consumed))
```

#### 5.5 Replace track_consumption()

```python
async def track_consumption(
    self,
    user_id: int,
    episode_id: int,
    minutes: float,
    description: str | None = None,
    episode_number: int | None = None
) -> UsageRecord:
    """
    Record episode generation consumption with proper source tracking.

    Allocation Priority:
    1. Monthly quota first (up to remaining balance)
    2. A-la-carte purchases (FIFO - oldest first)

    Args:
        user_id: User ID
        episode_id: Episode ID
        minutes: Actual audio duration in minutes
        description: Optional description
        episode_number: Optional episode number

    Returns:
        Created or existing UsageRecord

    Raises:
        ValueError: If insufficient credits available
    """
    # Check idempotency
    stmt = select(UsageRecord).where(
        UsageRecord.episode_id == episode_id,
        UsageRecord.record_type == "consumption"
    )
    result = await self.db.execute(stmt)
    existing = result.scalar_one_or_none()

    if existing:
        return existing

    total_minutes = int(minutes)

    # Calculate allocation
    monthly_remaining = await self._get_monthly_remaining(user_id)
    alacarte_balance = await self.get_alacarte_balance(user_id)

    from_monthly = min(monthly_remaining, total_minutes)
    from_alacarte = total_minutes - from_monthly

    # Validate sufficient credits
    if from_alacarte > alacarte_balance:
        raise ValueError(
            f"Insufficient credits. Need {total_minutes} minutes, "
            f"have {monthly_remaining} monthly + {alacarte_balance} a-la-carte"
        )

    # Create parent consumption record
    usage_record = UsageRecord(
        user_id=user_id,
        episode_id=episode_id,
        record_type="consumption",
        minutes=-total_minutes,
        expires_at=None,
        description=description or f"Episode generation ({minutes:.1f} minutes)"
    )
    self.db.add(usage_record)
    await self.db.flush()  # Get usage_record_id

    # Create consumption_records for source tracking
    if from_monthly > 0:
        monthly_record = ConsumptionRecord(
            usage_record_id=usage_record.usage_record_id,
            source_type="monthly",
            source_usage_record_id=None,
            minutes=from_monthly
        )
        self.db.add(monthly_record)

    if from_alacarte > 0:
        await self._consume_from_alacarte_fifo(
            user_id=user_id,
            usage_record_id=usage_record.usage_record_id,
            minutes_needed=from_alacarte
        )

    await self.db.commit()
    await self.db.refresh(usage_record)

    return usage_record
```

---

### Task 6: Unit Tests

**File**: `backend/tests/unit/models/test_consumption_record.py`

```python
"""Unit tests for ConsumptionRecord model (F081)."""

import pytest
from sqlalchemy.exc import IntegrityError

from app.models.consumption_record import ConsumptionRecord


class TestConsumptionRecordModel:
    """Tests for ConsumptionRecord model."""

    def test_consumption_record_creation(self, db_session):
        """Test creating a valid consumption record."""
        # First create a parent usage_record (mock or fixture)
        record = ConsumptionRecord(
            usage_record_id=1,  # Assume exists
            source_type="monthly",
            source_usage_record_id=None,
            minutes=60
        )
        assert record.source_type == "monthly"
        assert record.minutes == 60

    def test_source_type_must_be_valid(self, db_session):
        """Test that source_type only accepts 'monthly' or 'alacarte'."""
        record = ConsumptionRecord(
            usage_record_id=1,
            source_type="invalid",  # Invalid
            minutes=60
        )
        db_session.add(record)
        with pytest.raises(IntegrityError):
            db_session.commit()

    def test_minutes_must_be_positive(self, db_session):
        """Test that minutes must be > 0."""
        record = ConsumptionRecord(
            usage_record_id=1,
            source_type="monthly",
            minutes=0  # Invalid
        )
        db_session.add(record)
        with pytest.raises(IntegrityError):
            db_session.commit()

    def test_minutes_cannot_be_negative(self, db_session):
        """Test that negative minutes are rejected."""
        record = ConsumptionRecord(
            usage_record_id=1,
            source_type="monthly",
            minutes=-30  # Invalid
        )
        db_session.add(record)
        with pytest.raises(IntegrityError):
            db_session.commit()

    def test_alacarte_has_source_usage_record_id(self):
        """Test that alacarte records can have source_usage_record_id."""
        record = ConsumptionRecord(
            usage_record_id=1,
            source_type="alacarte",
            source_usage_record_id=2,  # Points to purchase
            minutes=30
        )
        assert record.source_usage_record_id == 2

    def test_monthly_has_null_source_usage_record_id(self):
        """Test that monthly records have NULL source_usage_record_id."""
        record = ConsumptionRecord(
            usage_record_id=1,
            source_type="monthly",
            source_usage_record_id=None,
            minutes=30
        )
        assert record.source_usage_record_id is None

    def test_repr(self):
        """Test string representation."""
        record = ConsumptionRecord(
            consumption_record_id=1,
            usage_record_id=1,
            source_type="monthly",
            minutes=60
        )
        repr_str = repr(record)
        assert "ConsumptionRecord" in repr_str
        assert "monthly" in repr_str
        assert "60" in repr_str
```

**File**: `backend/tests/unit/services/test_usage_service_f081.py`

```python
"""Unit tests for UsageService F081 consumption priority fix."""

import pytest
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch

from app.services.usage_service import UsageService
from app.models.billing import UsageRecord
from app.models.consumption_record import ConsumptionRecord


class TestUsageServiceF081:
    """Tests for F081 consumption priority logic."""

    @pytest.fixture
    def mock_db(self):
        """Create mock database session."""
        return AsyncMock()

    @pytest.fixture
    def mock_tier_service(self):
        """Create mock tier service."""
        service = AsyncMock()
        service.get_user_tier.return_value = "pro"
        tier_config = MagicMock()
        tier_config.monthly_minutes_quota = 240
        service.get_user_tier_config.return_value = tier_config
        return service

    @pytest.fixture
    def usage_service(self, mock_db, mock_tier_service):
        """Create UsageService instance."""
        return UsageService(mock_db, mock_tier_service)

    # --- Monthly-Only Consumption ---

    async def test_track_consumption_monthly_only(self, usage_service, mock_db):
        """Consume 60 min with 240 monthly available = all from monthly."""
        # Setup: 240 monthly remaining, 0 alacarte
        usage_service._get_monthly_remaining = AsyncMock(return_value=240)
        usage_service.get_alacarte_balance = AsyncMock(return_value=0)

        # Mock no existing consumption
        mock_db.execute.return_value.scalar_one_or_none.return_value = None
        mock_db.flush = AsyncMock()
        mock_db.commit = AsyncMock()
        mock_db.refresh = AsyncMock()

        result = await usage_service.track_consumption(
            user_id=1, episode_id=100, minutes=60
        )

        # Verify: Only monthly consumption record created
        add_calls = mock_db.add.call_args_list
        consumption_records = [
            c for c in add_calls
            if isinstance(c[0][0], ConsumptionRecord)
        ]
        assert len(consumption_records) == 1
        assert consumption_records[0][0][0].source_type == "monthly"
        assert consumption_records[0][0][0].minutes == 60

    # --- A-la-carte Only Consumption ---

    async def test_track_consumption_alacarte_only(self, usage_service, mock_db):
        """Consume 60 min with 0 monthly, 100 alacarte = all from alacarte."""
        usage_service._get_monthly_remaining = AsyncMock(return_value=0)
        usage_service.get_alacarte_balance = AsyncMock(return_value=100)
        usage_service._consume_from_alacarte_fifo = AsyncMock(return_value=[])

        mock_db.execute.return_value.scalar_one_or_none.return_value = None
        mock_db.flush = AsyncMock()
        mock_db.commit = AsyncMock()
        mock_db.refresh = AsyncMock()

        await usage_service.track_consumption(
            user_id=1, episode_id=100, minutes=60
        )

        # Verify: _consume_from_alacarte_fifo called with 60 minutes
        usage_service._consume_from_alacarte_fifo.assert_called_once()
        call_args = usage_service._consume_from_alacarte_fifo.call_args
        assert call_args[1]["minutes_needed"] == 60

    # --- Split Consumption ---

    async def test_track_consumption_split(self, usage_service, mock_db):
        """Consume 60 min with 30 monthly, 100 alacarte = split."""
        usage_service._get_monthly_remaining = AsyncMock(return_value=30)
        usage_service.get_alacarte_balance = AsyncMock(return_value=100)
        usage_service._consume_from_alacarte_fifo = AsyncMock(return_value=[])

        mock_db.execute.return_value.scalar_one_or_none.return_value = None
        mock_db.flush = AsyncMock()
        mock_db.commit = AsyncMock()
        mock_db.refresh = AsyncMock()

        await usage_service.track_consumption(
            user_id=1, episode_id=100, minutes=60
        )

        # Verify: Monthly record created for 30 min
        add_calls = mock_db.add.call_args_list
        monthly_records = [
            c for c in add_calls
            if isinstance(c[0][0], ConsumptionRecord) and c[0][0].source_type == "monthly"
        ]
        assert len(monthly_records) == 1
        assert monthly_records[0][0][0].minutes == 30

        # Verify: Alacarte called for remaining 30 min
        usage_service._consume_from_alacarte_fifo.assert_called_once()
        assert usage_service._consume_from_alacarte_fifo.call_args[1]["minutes_needed"] == 30

    # --- Idempotency ---

    async def test_consumption_idempotency(self, usage_service, mock_db):
        """Calling track_consumption twice for same episode returns existing."""
        existing_record = MagicMock(spec=UsageRecord)
        mock_db.execute.return_value.scalar_one_or_none.return_value = existing_record

        result = await usage_service.track_consumption(
            user_id=1, episode_id=100, minutes=60
        )

        assert result == existing_record
        mock_db.add.assert_not_called()

    # --- Insufficient Credits ---

    async def test_track_consumption_insufficient_credits(self, usage_service, mock_db):
        """Raise error when insufficient total credits."""
        usage_service._get_monthly_remaining = AsyncMock(return_value=20)
        usage_service.get_alacarte_balance = AsyncMock(return_value=30)

        mock_db.execute.return_value.scalar_one_or_none.return_value = None

        with pytest.raises(ValueError) as exc:
            await usage_service.track_consumption(
                user_id=1, episode_id=100, minutes=60  # Need 60, have 50
            )
        assert "Insufficient credits" in str(exc.value)

    # --- Balance Calculations ---

    async def test_get_alacarte_balance_with_consumption(self, usage_service, mock_db):
        """A-la-carte balance = purchases - alacarte consumption."""
        # Mock: 100 purchased, 40 consumed from alacarte
        mock_db.execute.return_value.scalar_one.side_effect = [100, 40]

        balance = await usage_service.get_alacarte_balance(user_id=1)

        assert balance == 60

    async def test_get_alacarte_balance_no_consumption(self, usage_service, mock_db):
        """A-la-carte balance = full purchases when no consumption."""
        mock_db.execute.return_value.scalar_one.side_effect = [100, 0]

        balance = await usage_service.get_alacarte_balance(user_id=1)

        assert balance == 100

    async def test_monthly_used_before_alacarte(self, usage_service, mock_db):
        """Monthly is used first; alacarte unchanged when monthly available."""
        # This is a behavioral test - monthly remaining should decrease,
        # alacarte should stay same
        usage_service._get_monthly_remaining = AsyncMock(return_value=240)
        usage_service.get_alacarte_balance = AsyncMock(return_value=100)
        usage_service._consume_from_alacarte_fifo = AsyncMock(return_value=[])

        mock_db.execute.return_value.scalar_one_or_none.return_value = None
        mock_db.flush = AsyncMock()
        mock_db.commit = AsyncMock()
        mock_db.refresh = AsyncMock()

        await usage_service.track_consumption(
            user_id=1, episode_id=100, minutes=60
        )

        # Verify: Alacarte NOT called (all from monthly)
        usage_service._consume_from_alacarte_fifo.assert_not_called()
```

---

### Task 7: Integration Tests

**File**: `backend/tests/integration/services/test_usage_service_f081.py`

```python
"""Integration tests for UsageService F081 consumption priority fix."""

import pytest
from datetime import datetime, timedelta

from app.models.billing import UsageRecord, Subscription, TierConfiguration
from app.models.consumption_record import ConsumptionRecord
from app.models.user import User
from app.services.usage_service import UsageService
from app.services.tier_service import TierService


@pytest.mark.asyncio
class TestUsageServiceF081Integration:
    """Integration tests for F081 consumption priority."""

    @pytest.fixture
    async def pro_user(self, db_session):
        """Create a pro user with subscription."""
        user = User(
            email="test@example.com",
            first_name="Test",
            last_name="User",
            hashed_password="hashed"
        )
        db_session.add(user)
        await db_session.flush()

        # Create pro subscription
        subscription = Subscription(
            user_id=user.user_id,
            tier_name="pro",
            status="active",
            current_period_start=datetime.utcnow().replace(day=1),
            current_period_end=(datetime.utcnow().replace(day=1) + timedelta(days=32)).replace(day=1)
        )
        db_session.add(subscription)
        await db_session.commit()

        return user

    @pytest.fixture
    async def usage_service(self, db_session):
        """Create UsageService instance."""
        tier_service = TierService(db_session)
        return UsageService(db_session, tier_service)

    async def test_full_consumption_flow_monthly_only(
        self, db_session, pro_user, usage_service
    ):
        """Pro user consumes within monthly quota."""
        # Consume 60 minutes (pro has 240 monthly)
        result = await usage_service.track_consumption(
            user_id=pro_user.user_id,
            episode_id=1,
            minutes=60
        )

        # Verify usage_record created
        assert result.record_type == "consumption"
        assert result.minutes == -60

        # Verify consumption_record created (monthly only)
        consumption_records = await db_session.execute(
            select(ConsumptionRecord).where(
                ConsumptionRecord.usage_record_id == result.usage_record_id
            )
        )
        records = list(consumption_records.scalars().all())
        assert len(records) == 1
        assert records[0].source_type == "monthly"
        assert records[0].minutes == 60

        # Verify balances
        monthly_used = await usage_service.get_monthly_usage(pro_user.user_id)
        assert monthly_used == 60

        alacarte = await usage_service.get_alacarte_balance(pro_user.user_id)
        assert alacarte == 0

    async def test_full_consumption_flow_with_alacarte(
        self, db_session, pro_user, usage_service
    ):
        """Pro user with purchased minutes, consume from monthly first."""
        # Add a-la-carte purchase
        purchase = UsageRecord(
            user_id=pro_user.user_id,
            record_type="purchase",
            minutes=100,
            expires_at=datetime.utcnow() + timedelta(days=365)
        )
        db_session.add(purchase)
        await db_session.commit()

        # Consume 60 minutes
        await usage_service.track_consumption(
            user_id=pro_user.user_id,
            episode_id=1,
            minutes=60
        )

        # Verify: Monthly used, alacarte unchanged
        monthly_used = await usage_service.get_monthly_usage(pro_user.user_id)
        assert monthly_used == 60

        alacarte = await usage_service.get_alacarte_balance(pro_user.user_id)
        assert alacarte == 100  # Unchanged!

    async def test_full_consumption_flow_split(
        self, db_session, pro_user, usage_service
    ):
        """Pro user exceeds monthly, uses alacarte for remainder."""
        # Add a-la-carte purchase
        purchase = UsageRecord(
            user_id=pro_user.user_id,
            record_type="purchase",
            minutes=100,
            expires_at=datetime.utcnow() + timedelta(days=365)
        )
        db_session.add(purchase)

        # First consume 220 minutes (within monthly)
        existing = UsageRecord(
            user_id=pro_user.user_id,
            record_type="consumption",
            minutes=-220,
            episode_id=999
        )
        db_session.add(existing)
        # Add consumption_record for the existing
        existing_cr = ConsumptionRecord(
            usage_record_id=existing.usage_record_id,
            source_type="monthly",
            minutes=220
        )
        db_session.add(existing_cr)
        await db_session.commit()

        # Now consume 60 more (only 20 monthly left)
        result = await usage_service.track_consumption(
            user_id=pro_user.user_id,
            episode_id=2,
            minutes=60
        )

        # Verify: Split consumption
        consumption_records = await db_session.execute(
            select(ConsumptionRecord).where(
                ConsumptionRecord.usage_record_id == result.usage_record_id
            )
        )
        records = list(consumption_records.scalars().all())
        assert len(records) == 2

        monthly_record = next(r for r in records if r.source_type == "monthly")
        alacarte_record = next(r for r in records if r.source_type == "alacarte")

        assert monthly_record.minutes == 20  # Remaining monthly
        assert alacarte_record.minutes == 40  # From purchase

        # Verify balances
        alacarte = await usage_service.get_alacarte_balance(pro_user.user_id)
        assert alacarte == 60  # 100 - 40 = 60

    async def test_fifo_consumption_from_multiple_purchases(
        self, db_session, pro_user, usage_service
    ):
        """FIFO: Oldest purchase consumed first."""
        # Add two purchases
        old_purchase = UsageRecord(
            user_id=pro_user.user_id,
            record_type="purchase",
            minutes=50,
            expires_at=datetime.utcnow() + timedelta(days=365),
            created_at=datetime.utcnow() - timedelta(days=30)  # Older
        )
        new_purchase = UsageRecord(
            user_id=pro_user.user_id,
            record_type="purchase",
            minutes=100,
            expires_at=datetime.utcnow() + timedelta(days=365),
            created_at=datetime.utcnow()  # Newer
        )
        db_session.add(old_purchase)
        db_session.add(new_purchase)

        # Exhaust monthly
        exhaust = UsageRecord(
            user_id=pro_user.user_id,
            record_type="consumption",
            minutes=-240,
            episode_id=999
        )
        db_session.add(exhaust)
        exhaust_cr = ConsumptionRecord(
            usage_record_id=exhaust.usage_record_id,
            source_type="monthly",
            minutes=240
        )
        db_session.add(exhaust_cr)
        await db_session.commit()

        # Consume 80 min from alacarte
        result = await usage_service.track_consumption(
            user_id=pro_user.user_id,
            episode_id=2,
            minutes=80
        )

        # Verify FIFO: Old purchase fully consumed, new partially
        consumption_records = await db_session.execute(
            select(ConsumptionRecord).where(
                ConsumptionRecord.usage_record_id == result.usage_record_id,
                ConsumptionRecord.source_type == "alacarte"
            )
        )
        records = list(consumption_records.scalars().all())

        # Should have 2 records: 50 from old, 30 from new
        assert len(records) == 2
        old_consumed = next(
            r for r in records
            if r.source_usage_record_id == old_purchase.usage_record_id
        )
        new_consumed = next(
            r for r in records
            if r.source_usage_record_id == new_purchase.usage_record_id
        )
        assert old_consumed.minutes == 50
        assert new_consumed.minutes == 30
```

---

### Task 8: Update db_datamodel.md

Add the new table documentation to `docs/db_datamodel.md` after the `usage_records` section:

```markdown
---

#### Table: `consumption_records`
- **Type**: Table
- **Description**: Tracks consumption source breakdown (monthly vs a-la-carte) for F081

**Fields**:
| Field | Type | Nullable | Default | Description |
|-------|------|----------|---------|-------------|
| consumption_record_id | INTEGER (PK) | NO | autoincrement | Primary key |
| usage_record_id | INTEGER (FK) | NO | - | Parent consumption record |
| source_type | VARCHAR(20) | NO | - | Credit source: 'monthly' or 'alacarte' |
| source_usage_record_id | INTEGER (FK) | YES | NULL | For alacarte: FK to purchase being consumed |
| minutes | INTEGER | NO | - | Positive: amount consumed from this source |
| created_at | TIMESTAMP WITH TIME ZONE | NO | now() | Creation timestamp |

**Constraints**:
- CHECK: `ck_consumption_records_valid_source_type` - source_type IN ('monthly', 'alacarte')
- CHECK: `ck_consumption_records_positive_minutes` - minutes > 0

**Foreign Keys**:
- usage_record_id → usage_records(usage_record_id) ON DELETE CASCADE
- source_usage_record_id → usage_records(usage_record_id) ON DELETE SET NULL

**Indexes**:
- PRIMARY KEY: (consumption_record_id)
- INDEX: `idx_consumption_records_usage` on (usage_record_id)
- INDEX: `idx_consumption_records_source` on (source_type)
- INDEX: `idx_consumption_records_source_usage` on (source_usage_record_id)

**Notes**:
- Each `usage_records` consumption entry may have 1-2 `consumption_records`
- Monthly consumption has `source_usage_record_id = NULL`
- A-la-carte consumption links to the specific purchase (FIFO tracking)
- Created by F081 to fix credit consumption priority bug
```

Also update the table count in the header:
```markdown
**Table Count**: 56 tables (was 55)
```

And add to the Payment & Subscription category:
```markdown
- Payment & Subscription: 8 tables (was 7) - Added consumption_records
```

---

## Validation

After implementation, verify:

```bash
# 1. Migration
alembic upgrade head
# Should create consumption_records table

# 2. Unit tests
pytest backend/tests/unit/models/test_consumption_record.py -v
pytest backend/tests/unit/services/test_usage_service_f081.py -v

# 3. Integration tests
pytest backend/tests/integration/services/test_usage_service_f081.py -v

# 4. All tests pass
pytest backend/tests/ -v --tb=short

# 5. Coverage check
pytest backend/tests/ --cov=app/services/usage_service --cov-report=term-missing
# Target: >= 90% on usage_service.py
```

## Completion Checklist

- [ ] Migration created and runs successfully
- [ ] ConsumptionRecord model created
- [ ] UsageRecord relationship added
- [ ] models/__init__.py updated
- [ ] UsageService methods fixed:
  - [ ] `get_monthly_usage()` uses consumption_records
  - [ ] `get_alacarte_balance()` deducts consumption
  - [ ] `track_consumption()` creates consumption_records
  - [ ] `_consume_from_alacarte_fifo()` implemented
  - [ ] `_get_purchase_remaining()` implemented
- [ ] Unit tests written and passing (>= 90% coverage)
- [ ] Integration tests written and passing (>= 80% coverage)
- [ ] `docs/db_datamodel.md` updated
- [ ] All existing tests still pass
