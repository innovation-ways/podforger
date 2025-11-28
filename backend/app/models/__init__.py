"""
Models package.

Imports all SQLAlchemy models for registration with Base metadata.
"""

# Base class
from app.core.database import Base

# Core models
from app.models.podcast import Podcast
from app.models.caster import Caster, CasterRole
from app.models.caster_reference import CasterReference
from app.models.caster_ref import CasterRef
from app.models.podforger_config import PodforgerConfig
from app.models.episode import Episode, EpisodeSegment, EpisodeStatus, SegmentType
from app.models.episode_status_mapping import EpisodeStatusMapping
from app.models.user import User
from app.models.user_preference import UserPreference
from app.models.content_area import ContentArea, PodcastContentArea, ContentAreaRSSSource

# RSS models
from app.models.rss import RSSSource, RSSArticle, RSSFetchJob

# LLM models
from app.models.llm import LLMConfiguration
from app.models.llm_extended import (
    LLMUsageLog,
    PromptTemplate,
    TopicResearchJob,
    TopicSearchResult,
)

# Classification models
from app.models.classification import ClassificationJob, RSSArticleClassification
# Alias for compatibility
ClassifiedArticle = RSSArticleClassification

# Topic models
from app.models.topic import Topic, EpisodeTopic, PodcastTopic, EpisodeArticle

# Association models
from app.models.associations import (
    PodcastRSSSource,
    EpisodeSegmentCaster,
    ScheduledEpisode,
    UserRole,
    UserSession,
    UserAPIKey,
    UserPodcast,
    UserSubscription,
    MinutePurchase,
    PodcastRSSArticle,
    PodcastConfig,
)

# Task system models
from app.models.task_queue import TaskQueue, TaskStatus
from app.models.scheduled_task import ScheduledTask
from app.models.schedule_run_history import ScheduleRunHistory

# Notification models (DD-F060)
from app.models.user_notification import UserNotification

# Audit & monitoring models
from app.models.audit import AuditLog, SecurityIncident, Metric

# Email verification models
from app.models.email_verification_event import EmailVerificationEvent
from app.models.email_change_request import EmailChangeRequest

# Audio models
from app.models.audio import AudioGenerationJob, AudioFile, EpisodePublishingJob

# TTS models
from app.models.tts_job import TTSJob
from app.models.tts_worker import TTSWorker

# Billing models (F047, F048)
from app.models.billing import (
    SubscriptionPlan,
    TierConfiguration,
    Subscription,
    PaymentMethod,
    Invoice,
    UsageRecord,
    StripeWebhookEvent,
)

__all__ = [
    # Base
    "Base",
    # Core
    "Podcast",
    "Caster",
    "CasterRole",
    "CasterReference",
    "CasterRef",
    "PodforgerConfig",
    "Episode",
    "EpisodeSegment",
    "EpisodeStatus",
    "SegmentType",
    "EpisodeStatusMapping",
    "User",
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
    # Billing (F047, F048)
    "SubscriptionPlan",
    "TierConfiguration",
    "Subscription",
    "PaymentMethod",
    "Invoice",
    "UsageRecord",
    "StripeWebhookEvent",
]
