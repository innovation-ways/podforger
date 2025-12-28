"""
Celery Application Configuration

Provides async task queue for episode generation and background processing.
"""

import structlog
from celery import Celery
from celery.schedules import crontab

from app.core.config import settings

logger = structlog.get_logger(__name__)

# Create Celery app
celery_app = Celery(
    "podforger",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
)

# Celery Configuration
celery_app.conf.update(
    # Task execution
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    # Task routing
    task_routes={
        "app.tasks.episode_tasks.*": {"queue": "episodes"},
        "app.tasks.classification_tasks.*": {"queue": "classification"},
        "app.tasks.rss_tasks.*": {"queue": "rss"},
    },
    # Task execution limits
    task_time_limit=3600,  # 1 hour hard limit
    task_soft_time_limit=3000,  # 50 minutes soft limit
    task_acks_late=True,  # Acknowledge task after execution
    task_reject_on_worker_lost=True,  # Reject task if worker dies
    # Result backend
    result_expires=86400,  # Results expire after 24 hours
    result_extended=True,  # Store additional metadata
    # Worker configuration
    worker_prefetch_multiplier=1,  # Fetch one task at a time (for long-running tasks)
    worker_max_tasks_per_child=100,  # Restart worker after 100 tasks (prevent memory leaks)
    # Monitoring
    worker_send_task_events=True,
    task_send_sent_event=True,
)

# Periodic Task Schedule
celery_app.conf.beat_schedule = {
    # RSS fetch every hour
    "fetch-rss-feeds": {
        "task": "app.tasks.rss_tasks.fetch_all_active_rss_sources",
        "schedule": crontab(minute=0),  # Every hour at :00
        "options": {"queue": "rss"},
    },
    # Classification job every 2 hours
    "classify-articles": {
        "task": "app.tasks.classification_tasks.run_scheduled_classification",
        "schedule": crontab(minute=0, hour="*/2"),  # Every 2 hours
        "options": {"queue": "classification"},
    },
    # Episode generation daily at 6 AM
    "generate-daily-episodes": {
        "task": "app.tasks.episode_tasks.generate_daily_episodes",
        "schedule": crontab(hour=6, minute=0),  # 6:00 AM daily
        "options": {"queue": "episodes"},
    },
}

# Auto-discover tasks from all apps
celery_app.autodiscover_tasks(
    [
        "app.tasks.episode_tasks",
        "app.tasks.classification_tasks",
        "app.tasks.rss_tasks",
    ]
)

logger.info(
    "celery_app_configured",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
)
