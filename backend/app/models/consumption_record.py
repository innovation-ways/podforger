"""
ConsumptionRecord model for F081 credit source tracking.

Tracks the source breakdown of credit consumption (monthly vs a-la-carte)
with FIFO support for a-la-carte purchases.
"""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.billing import UsageRecord


class ConsumptionRecord(Base):
    """
    Tracks the source breakdown of credit consumption.

    Each usage_record with type='consumption' may have 1-2 consumption_records:
    - One for monthly quota usage (source_type='monthly')
    - One or more for a-la-carte usage (source_type='alacarte', FIFO from oldest purchases)

    Attributes:
        consumption_record_id: Primary key
        usage_record_id: FK to parent consumption record in usage_records
        source_type: 'monthly' or 'alacarte'
        source_usage_record_id: For alacarte, FK to the purchase being consumed
        minutes: Positive integer, amount consumed from this source
        created_at: Timestamp of record creation

    Business Logic:
        - Monthly consumption has source_usage_record_id = NULL
        - A-la-carte consumption links to the specific purchase (FIFO tracking)
        - Split consumption creates 2 records (1 monthly + 1+ alacarte)
    """

    __tablename__ = "consumption_records"

    consumption_record_id: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )
    usage_record_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("usage_records.usage_record_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    source_type: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    source_usage_record_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("usage_records.usage_record_id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Relationships
    usage_record: Mapped["UsageRecord"] = relationship(
        "UsageRecord", foreign_keys=[usage_record_id], back_populates="consumption_breakdown"
    )
    source_purchase: Mapped["UsageRecord | None"] = relationship(
        "UsageRecord", foreign_keys=[source_usage_record_id]
    )

    __table_args__ = (
        CheckConstraint("source_type IN ('monthly', 'alacarte')", name="valid_source_type"),
        CheckConstraint("minutes > 0", name="positive_minutes"),
    )

    def __repr__(self) -> str:
        return (
            f"<ConsumptionRecord(id={self.consumption_record_id}, "
            f"source={self.source_type}, minutes={self.minutes})>"
        )
