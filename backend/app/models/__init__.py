"""
Models package.

Imports all SQLAlchemy models for registration with Base metadata.
"""

# Base class
from app.core.database import Base

# Topic models
# Association models
from app.models.associations import (
    EpisodeSegmentCaster,
    MinutePurchase,
    PodcastConfig,
    PodcastRSSArticle,
    PodcastRSSSource,
    ScheduledEpisode,
    UserAPIKey,
    UserPodcast,
    UserRole,
    UserSession,
    UserSubscription,
)

# Audio models
from app.models.audio import AudioFile, AudioGenerationJob, EpisodePublishingJob

# Audit & monitoring models
from app.models.audit import AuditLog, Metric, SecurityIncident

# Billing models (F047, F048, F084)
from app.models.billing import (
    Invoice,
    PaymentMethod,
    StripeWebhookEvent,
    Subscription,
    SubscriptionPlan,
    TierConfiguration,
    UsageRecord,
)
from app.models.caster import Caster, CasterRole
from app.models.caster_ref import CasterRef

# Classification models
from app.models.classification import ClassificationJob, RSSArticleClassification

# Consumption tracking (F081)
from app.models.consumption_record import ConsumptionRecord
from app.models.content_area import ContentArea, ContentAreaRSSSource, PodcastContentArea
from app.models.email_change_request import EmailChangeRequest

# Email verification models
from app.models.email_verification_event import EmailVerificationEvent
from app.models.episode import Episode, EpisodeSegment, EpisodeStatus, SegmentType
from app.models.episode_status_mapping import EpisodeStatusMapping
from app.models.episode_sub_segment import (
    EpisodeSubSegment,
    SubSegmentStatus,
    SubSegmentType,
)

# Feedback models (F080)
from app.models.feedback_submission import FeedbackSubmission

# LLM models
from app.models.llm import LLMConfiguration
from app.models.llm_extended import (
    LLMUsageLog,
    PromptTemplate,
    TopicResearchJob,
    TopicSearchResult,
)
from app.models.minute_package import MinutePackage
from app.models.password_reset_token import PasswordResetToken

# Core models
from app.models.podcast import Podcast
from app.models.podforger_config import PodforgerConfig

# RSS models
from app.models.rss import RSSArticle, RSSFetchJob, RSSSource
from app.models.schedule_run_history import ScheduleRunHistory
from app.models.scheduled_task import ScheduledTask

# Task system models
from app.models.task_queue import TaskQueue, TaskStatus
from app.models.topic import EpisodeArticle, EpisodeTopic, PodcastTopic, Topic

# TTS models
from app.models.tts_job import TTSJob
from app.models.tts_worker import TTSWorker
from app.models.user import User, UserStatus
from app.models.user_episode_view import UserEpisodeView

# Notification models (DD-F060)
from app.models.user_notification import UserNotification

# Public Library Subscriptions (F083)
from app.models.user_podcast_subscription import UserPodcastSubscription
from app.models.user_preference import UserPreference

# Alias for compatibility
ClassifiedArticle = RSSArticleClassification

__all__ = [
    # Base
    "Base",
    # Core
    "Podcast",
    "Caster",
    "CasterRole",
    "CasterRef",
    "PodforgerConfig",
    "Episode",
    "EpisodeSegment",
    "EpisodeStatus",
    "SegmentType",
    "EpisodeStatusMapping",
    # F111: Sub-segments for parallel TTS
    "EpisodeSubSegment",
    "SubSegmentStatus",
    "SubSegmentType",
    "User",
    "UserStatus",
    "UserPreference",
    "ContentArea",
    "PodcastContentArea",
    "ContentAreaRSSSource",
    # RSS
    "RSSSource",
    "RSSArticle",
    "RSSFetchJob",
    # LLM
    "LLMConfiguration",
    "LLMUsageLog",
    "PromptTemplate",
    "TopicResearchJob",
    "TopicSearchResult",
    # Classification
    "ClassificationJob",
    "RSSArticleClassification",
    "ClassifiedArticle",
    # Topics
    "Topic",
    "EpisodeTopic",
    "PodcastTopic",
    "EpisodeArticle",
    # Associations
    "PodcastRSSSource",
    "EpisodeSegmentCaster",
    "ScheduledEpisode",
    "UserRole",
    "UserSession",
    "UserAPIKey",
    "UserPodcast",
    "UserSubscription",
    "MinutePurchase",
    "PodcastRSSArticle",
    "PodcastConfig",
    # Task System
    "TaskQueue",
    "TaskStatus",
    "ScheduledTask",
    "ScheduleRunHistory",
    # Notifications (DD-F060)
    "UserNotification",
    # Feedback (F080)
    "FeedbackSubmission",
    # Consumption Tracking (F081)
    "ConsumptionRecord",
    # Public Library Subscriptions (F083)
    "UserPodcastSubscription",
    "UserEpisodeView",
    # Audit
    "AuditLog",
    "SecurityIncident",
    "Metric",
    # Email Verification
    "EmailVerificationEvent",
    "EmailChangeRequest",
    # Audio
    "AudioGenerationJob",
    "AudioFile",
    "EpisodePublishingJob",
    # TTS
    "TTSJob",
    "TTSWorker",
    # Billing (F047, F048, F084)
    "SubscriptionPlan",
    "TierConfiguration",
    "Subscription",
    "PaymentMethod",
    "Invoice",
    "UsageRecord",
    "StripeWebhookEvent",
    "MinutePackage",
    "PasswordResetToken",
]
