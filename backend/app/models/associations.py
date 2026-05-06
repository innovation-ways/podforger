"""
Association and relationship tables.

Junction tables for many-to-many relationships.
"""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    DECIMAL,
    TIMESTAMP,
    Boolean,
    CheckConstraint,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from app.core.database import Base


class PodcastRSSSource(Base):
    """RSS sources associated with podcasts."""

    __tablename__ = "podcast_rss_sources"

    # Primary Key
    podcast_rss_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    podcast_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("podcasts.podcast_id", ondelete="CASCADE"), nullable=False
    )
    rss_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("rss_sources.rss_id", ondelete="CASCADE"), nullable=False
    )

    # Constraints
    __table_args__ = (UniqueConstraint("podcast_id", "rss_id", name="uq_podcast_rss"),)

    def __repr__(self) -> str:
        return f"<PodcastRSSSource(podcast_id={self.podcast_id}, rss_id={self.rss_id})>"


class EpisodeSegmentCaster(Base):
    """Caster assignments to episode segments."""

    __tablename__ = "episode_segment_casters"

    # Primary Key
    segment_caster_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    segment_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("episode_segments.segment_id", ondelete="CASCADE"), nullable=False
    )
    caster_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("casters.caster_id", ondelete="CASCADE"), nullable=False
    )

    # Configuration
    caster_order: Mapped[int] = mapped_column(Integer, nullable=False)

    # Constraints
    __table_args__ = (UniqueConstraint("segment_id", "caster_id", name="uq_segment_caster"),)

    def __repr__(self) -> str:
        return f"<EpisodeSegmentCaster(segment_id={self.segment_id}, caster_id={self.caster_id})>"


class ScheduledEpisode(Base):
    """Episode scheduling configuration."""

    __tablename__ = "scheduled_episodes"

    # Primary Key
    schedule_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    podcast_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("podcasts.podcast_id", ondelete="CASCADE"), nullable=False
    )

    # Schedule Configuration
    schedule_type: Mapped[str] = mapped_column(String(20), nullable=False)
    schedule_interval_hours: Mapped[int | None] = mapped_column(Integer, nullable=True)
    schedule_time: Mapped[str | None] = mapped_column(String(8), nullable=True)
    schedule_days: Mapped[str | None] = mapped_column(String(50), nullable=True)

    # Status
    is_active: Mapped[int] = mapped_column(Integer, nullable=False, server_default="1")

    # Timestamps
    next_run_date: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True), nullable=True)
    created_date: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )

    def __repr__(self) -> str:
        return f"<ScheduledEpisode(id={self.schedule_id}, podcast_id={self.podcast_id}, type={self.schedule_type})>"


class UserRole(Base):
    """User role assignments (if needed beyond user table role field)."""

    __tablename__ = "user_roles"

    # Primary Key
    user_role_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False
    )

    # Role Configuration
    role_name: Mapped[str] = mapped_column(String(50), nullable=False)
    granted_by: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True
    )

    # Timestamps
    granted_date: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )

    def __repr__(self) -> str:
        return f"<UserRole(user_id={self.user_id}, role={self.role_name})>"


class UserSession(Base):
    """User session tracking."""

    __tablename__ = "user_sessions"

    # Primary Key
    session_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False
    )

    # Session Data
    session_token: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    ip_address: Mapped[str | None] = mapped_column(String(45), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Timestamps
    created_date: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )
    expires_at: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), nullable=False)
    last_activity: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True), nullable=True)

    def __repr__(self) -> str:
        return f"<UserSession(id={self.session_id}, user_id={self.user_id})>"


class UserAPIKey(Base):
    """API key management for users."""

    __tablename__ = "user_api_keys"

    # Primary Key
    api_key_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False
    )

    # API Key Data
    key_name: Mapped[str] = mapped_column(String(200), nullable=False)
    api_key: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    is_active: Mapped[int] = mapped_column(Integer, nullable=False, server_default="1")

    # Timestamps
    created_date: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )
    last_used_date: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True), nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True), nullable=True)

    def __repr__(self) -> str:
        return f"<UserAPIKey(id={self.api_key_id}, name='{self.key_name}')>"


class UserPodcast(Base):
    """
    User-podcast ownership and collaboration junction table.

    Tracks which users own or collaborate on which podcasts with role-based access.
    """

    __tablename__ = "user_podcasts"

    # Primary Key
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False
    )
    podcast_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("podcasts.podcast_id", ondelete="CASCADE"), nullable=False
    )

    # Role Configuration
    role: Mapped[str] = mapped_column(String(20), nullable=False, server_default="owner")

    # Timestamps
    created_date: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )

    # Constraints
    __table_args__ = (
        UniqueConstraint("user_id", "podcast_id", name="uq_user_podcast"),
        CheckConstraint("role IN ('owner', 'editor', 'viewer')", name="ck_user_podcast_role"),
    )

    def __repr__(self) -> str:
        return (
            f"<UserPodcast(user_id={self.user_id}, podcast_id={self.podcast_id}, role={self.role})>"
        )


class UserSubscription(Base):
    """
    User payment subscriptions and plan details.

    Tracks user subscription plans, quotas, and billing information.
    """

    __tablename__ = "user_subscriptions"

    # Primary Key
    subscription_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, unique=True
    )

    # Stripe Integration
    stripe_subscription_id: Mapped[str | None] = mapped_column(
        String(255), nullable=True, unique=True
    )
    stripe_customer_id: Mapped[str | None] = mapped_column(String(255), nullable=True)

    # Plan Configuration
    plan_name: Mapped[str] = mapped_column(String(50), nullable=False, server_default="free")
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default="active")

    # Quota Management
    minute_quota: Mapped[int] = mapped_column(Integer, nullable=False, server_default="60")
    minutes_used: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")

    # Billing Period
    period_start: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )
    period_end: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True), nullable=True)
    cancel_at_period_end: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="false"
    )

    # Timestamps
    created_date: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )
    updated_date: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    # Constraints
    __table_args__ = (
        CheckConstraint(
            "plan_name IN ('free', 'basic', 'pro', 'enterprise')", name="ck_user_subscription_plan"
        ),
        CheckConstraint(
            "status IN ('active', 'cancelled', 'expired', 'past_due')",
            name="ck_user_subscription_status",
        ),
        CheckConstraint("minute_quota >= 0", name="ck_user_subscription_quota"),
        CheckConstraint("minutes_used >= 0", name="ck_user_subscription_used"),
    )

    def __repr__(self) -> str:
        return f"<UserSubscription(user_id={self.user_id}, plan={self.plan_name}, status={self.status})>"


class MinutePurchase(Base):
    """
    A-la-carte minute purchases tracking.

    Records individual minute purchases outside of subscriptions.
    """

    __tablename__ = "minute_purchases"

    # Primary Key
    purchase_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False
    )

    # Stripe Integration
    stripe_payment_intent: Mapped[str | None] = mapped_column(String(255), nullable=True)

    # Purchase Details
    minutes_purchased: Mapped[int] = mapped_column(Integer, nullable=False)
    price_usd: Mapped[Decimal] = mapped_column(DECIMAL(10, 2), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default="pending")

    # Timestamps
    created_date: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )

    # Constraints
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'completed', 'failed', 'refunded')",
            name="ck_minute_purchase_status",
        ),
        CheckConstraint("minutes_purchased > 0", name="ck_minute_purchase_positive"),
        CheckConstraint("price_usd >= 0", name="ck_minute_purchase_price"),
    )

    def __repr__(self) -> str:
        return f"<MinutePurchase(id={self.purchase_id}, user_id={self.user_id}, minutes={self.minutes_purchased})>"


class PodcastRSSArticle(Base):
    """
    Podcast-specific article selection tracking.

    Junction table tracking which articles are selected for which podcasts.
    """

    __tablename__ = "podcast_rss_articles"

    # Primary Key
    podcast_article_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    podcast_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("podcasts.podcast_id", ondelete="CASCADE"), nullable=False
    )
    article_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("rss_articles.article_id", ondelete="CASCADE"), nullable=False
    )
    classification_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("rss_article_classifications.classification_id", ondelete="SET NULL"),
        nullable=True,
    )
    episode_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("episodes.episode_id", ondelete="SET NULL"), nullable=True
    )

    # Selection Configuration
    relevance_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    should_include: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")

    # Timestamps
    selected_date: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True), nullable=True)
    used_date: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True), nullable=True)
    created_date: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )

    # Constraints
    __table_args__ = (UniqueConstraint("podcast_id", "article_id", name="uq_podcast_article"),)

    def __repr__(self) -> str:
        return f"<PodcastRSSArticle(podcast_id={self.podcast_id}, article_id={self.article_id})>"


class PodcastConfig(Base):
    """
    Podcast-specific configuration overrides.

    Stores podcast-level configuration that overrides global settings.
    """

    __tablename__ = "podcast_config"

    # Primary Key
    config_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    podcast_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("podcasts.podcast_id", ondelete="CASCADE"), nullable=False
    )

    # Configuration
    config_name: Mapped[str] = mapped_column(String(100), nullable=False)
    config_value: Mapped[str] = mapped_column(Text, nullable=False)

    # Timestamps
    created_date: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )
    updated_date: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    # Constraints
    __table_args__ = (UniqueConstraint("podcast_id", "config_name", name="uq_podcast_config"),)

    def __repr__(self) -> str:
        return f"<PodcastConfig(podcast_id={self.podcast_id}, config_name={self.config_name})>"
