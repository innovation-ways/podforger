"""
Episode Status Mapping model.

Maps internal database episode status values to user-friendly display statuses
with icons and colors for frontend presentation.
"""

from datetime import datetime

from sqlalchemy import TIMESTAMP, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from app.core.database import Base


class EpisodeStatusMapping(Base):
    """
    Maps internal episode status values to user-friendly display values.

    This table provides frontend presentation metadata for each episode status,
    including display labels, icons, and color codes.
    """

    __tablename__ = "episode_status_mappings"

    # Primary Key
    mapping_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Status Values
    db_status: Mapped[str] = mapped_column(String(50), nullable=False, unique=True, index=True)
    display_status: Mapped[str] = mapped_column(String(50), nullable=False)

    # Presentation Metadata
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    icon: Mapped[str | None] = mapped_column(String(50), nullable=True)
    color: Mapped[str | None] = mapped_column(String(50), nullable=True)

    # Timestamps
    created_date: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )
    updated_date: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    def __repr__(self) -> str:
        return f"<EpisodeStatusMapping(db_status='{self.db_status}', display_status='{self.display_status}')>"
