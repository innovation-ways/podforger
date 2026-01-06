"""
Task executors package.

Contains task executor implementations and registry.
"""

from app.tasks import (
    audio_tasks,  # noqa: F401
    classification_tasks,  # noqa: F401
    cleanup_tasks,  # noqa: F401 - DD-F060 notification cleanup
    episode_tasks,  # noqa: F401
    notification_tasks,  # noqa: F401 - F106 deferred episode notifications
    rss_tasks,  # noqa: F401
    subscription_tasks,  # noqa: F401 - F082 monthly quota grants
)
from app.tasks.registry import get_task_executor, list_registered_tasks, register_task

__all__ = ["register_task", "get_task_executor", "list_registered_tasks"]
