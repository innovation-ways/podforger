"""
Association and relationship tables.

Junction tables for many-to-many relationships.
"""

from sqlalchemy import (
    DECIMAL,
    TIMESTAMP,
    Boolean,
    CheckConstraint,
    Column,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.sql import func

from app.core.database import Base


class PodcastRSSSource(Base):
    """RSS sources associated with podcasts."""

    __tablename__ = "podcast_rss_sources"

    # Primary Key
    podcast_rss_id = Column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    podcast_id = Column(
        Integer, ForeignKey("podcasts.podcast_id", ondelete="CASCADE"), nullable=False
    )
    rss_id = Column(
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
    segment_caster_id = Column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    segment_id = Column(
        Integer, ForeignKey("episode_segments.segment_id", ondelete="CASCADE"), nullable=False
    )
    caster_id = Column(
        Integer, ForeignKey("casters.caster_id", ondelete="CASCADE"), nullable=False
    )

    # Configuration
    caster_order = Column(Integer, nullable=False)

    # Constraints
    __table_args__ = (
        UniqueConstraint("segment_id", "caster_id", name="uq_segment_caster"),
    )

    def __repr__(self) -> str:
        return f"<EpisodeSegmentCaster(segment_id={self.segment_id}, caster_id={self.caster_id})>"


class ScheduledEpisode(Base):
    """Episode scheduling configuration."""

    __tablename__ = "scheduled_episodes"

    # Primary Key
    schedule_id = Column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    podcast_id = Column(
        Integer, ForeignKey("podcasts.podcast_id", ondelete="CASCADE"), nullable=False
    )

    # Schedule Configuration
    schedule_type = Column(String(20), nullable=False)
    schedule_interval_hours = Column(Integer, nullable=True)
    schedule_time = Column(String(8), nullable=True)
    schedule_days = Column(String(50), nullable=True)

    # Status
    is_active = Column(Integer, nullable=False, server_default="1")

    # Timestamps
    next_run_date = Column(TIMESTAMP(timezone=True), nullable=True)
    created_date = Column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )

    def __repr__(self) -> str:
        return f"<ScheduledEpisode(id={self.schedule_id}, podcast_id={self.podcast_id}, type={self.schedule_type})>"


class UserRole(Base):
    """User role assignments (if needed beyond user table role field)."""

    __tablename__ = "user_roles"

    # Primary Key
    user_role_id = Column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    user_id = Column(
        Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False
    )

    # Role Configuration
    role_name = Column(String(50), nullable=False)
    granted_by = Column(Integer, ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True)

    # Timestamps
    granted_date = Column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )

    def __repr__(self) -> str:
        return f"<UserRole(user_id={self.user_id}, role={self.role_name})>"


class UserSession(Base):
    """User session tracking."""

    __tablename__ = "user_sessions"

    # Primary Key
    session_id = Column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    user_id = Column(
        Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False
    )

    # Session Data
    session_token = Column(String(255), nullable=False, unique=True)
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(Text, nullable=True)

    # Timestamps
    created_date = Column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )
    expires_at = Column(TIMESTAMP(timezone=True), nullable=False)
    last_activity = Column(TIMESTAMP(timezone=True), nullable=True)

    def __repr__(self) -> str:
        return f"<UserSession(id={self.session_id}, user_id={self.user_id})>"


class UserAPIKey(Base):
    """API key management for users."""

    __tablename__ = "user_api_keys"

    # Primary Key
    api_key_id = Column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    user_id = Column(
        Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False
    )

    # API Key Data
    key_name = Column(String(200), nullable=False)
    api_key = Column(String(255), nullable=False, unique=True)
    is_active = Column(Integer, nullable=False, server_default="1")

    # Timestamps
    created_date = Column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )
    last_used_date = Column(TIMESTAMP(timezone=True), nullable=True)
    expires_at = Column(TIMESTAMP(timezone=True), nullable=True)

    def __repr__(self) -> str:
        return f"<UserAPIKey(id={self.api_key_id}, name='{self.key_name}')>"


class UserPodcast(Base):
    """
    User-podcast ownership and collaboration junction table.

    Tracks which users own or collaborate on which podcasts with role-based access.
    """

    __tablename__ = "user_podcasts"

    # Primary Key
    id = Column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    user_id = Column(
        Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False
    )
    podcast_id = Column(
        Integer, ForeignKey("podcasts.podcast_id", ondelete="CASCADE"), nullable=False
    )

    # Role Configuration
    role = Column(String(20), nullable=False, server_default="owner")

    # Timestamps
    created_date = Column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )

    # Constraints
    __table_args__ = (
        UniqueConstraint("user_id", "podcast_id", name="uq_user_podcast"),
        CheckConstraint("role IN ('owner', 'editor', 'viewer')", name="ck_user_podcast_role"),
    )

    def __repr__(self) -> str:
        return f"<UserPodcast(user_id={self.user_id}, podcast_id={self.podcast_id}, role={self.role})>"


class UserSubscription(Base):
    """
    User payment subscriptions and plan details.

    Tracks user subscription plans, quotas, and billing information.
    """

    __tablename__ = "user_subscriptions"

    # Primary Key
    subscription_id = Column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    user_id = Column(
        Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, unique=True
    )

    # Stripe Integration
    stripe_subscription_id = Column(String(255), nullable=True, unique=True)
    stripe_customer_id = Column(String(255), nullable=True)

    # Plan Configuration
    plan_name = Column(String(50), nullable=False, server_default="free")
    status = Column(String(20), nullable=False, server_default="active")

    # Quota Management
    minute_quota = Column(Integer, nullable=False, server_default="60")
    minutes_used = Column(Integer, nullable=False, server_default="0")

    # Billing Period
    period_start = Column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )
    period_end = Column(TIMESTAMP(timezone=True), nullable=True)
    cancel_at_period_end = Column(Boolean, nullable=False, server_default="false")

    # Timestamps
    created_date = Column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )
    updated_date = Column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    # Constraints
    __table_args__ = (
        CheckConstraint(
            "plan_name IN ('free', 'basic', 'pro', 'enterprise')",
            name="ck_user_subscription_plan"
        ),
        CheckConstraint(
            "status IN ('active', 'cancelled', 'expired', 'past_due')",
            name="ck_user_subscription_status"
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
    purchase_id = Column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    user_id = Column(
        Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False
    )

    # Stripe Integration
    stripe_payment_intent = Column(String(255), nullable=True)

    # Purchase Details
    minutes_purchased = Column(Integer, nullable=False)
    price_usd = Column(DECIMAL(10, 2), nullable=False)
    status = Column(String(20), nullable=False, server_default="pending")

    # Timestamps
    created_date = Column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )

    # Constraints
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'completed', 'failed', 'refunded')",
            name="ck_minute_purchase_status"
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
    podcast_article_id = Column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    podcast_id = Column(
        Integer, ForeignKey("podcasts.podcast_id", ondelete="CASCADE"), nullable=False
    )
    article_id = Column(
        Integer, ForeignKey("rss_articles.article_id", ondelete="CASCADE"), nullable=False
    )
    classification_id = Column(
        Integer, ForeignKey("rss_article_classifications.classification_id", ondelete="SET NULL"), nullable=True
    )
    episode_id = Column(
        Integer, ForeignKey("episodes.episode_id", ondelete="SET NULL"), nullable=True
    )

    # Selection Configuration
    relevance_score = Column(Float, nullable=True)
    should_include = Column(Boolean, nullable=False, server_default="false")

    # Timestamps
    selected_date = Column(TIMESTAMP(timezone=True), nullable=True)
    used_date = Column(TIMESTAMP(timezone=True), nullable=True)
    created_date = Column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )

    # Constraints
    __table_args__ = (
        UniqueConstraint("podcast_id", "article_id", name="uq_podcast_article"),
    )

    def __repr__(self) -> str:
        return f"<PodcastRSSArticle(podcast_id={self.podcast_id}, article_id={self.article_id})>"


class PodcastConfig(Base):
    """
    Podcast-specific configuration overrides.

    Stores podcast-level configuration that overrides global settings.
    """

    __tablename__ = "podcast_config"

    # Primary Key
    config_id = Column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    podcast_id = Column(
        Integer, ForeignKey("podcasts.podcast_id", ondelete="CASCADE"), nullable=False
    )

    # Configuration
    config_name = Column(String(100), nullable=False)
    config_value = Column(Text, nullable=False)

    # Timestamps
    created_date = Column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )
    updated_date = Column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    # Constraints
    __table_args__ = (
        UniqueConstraint("podcast_id", "config_name", name="uq_podcast_config"),
    )

    def __repr__(self) -> str:
        return f"<PodcastConfig(podcast_id={self.podcast_id}, config_name={self.config_name})>"
