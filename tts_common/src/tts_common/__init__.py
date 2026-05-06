"""
Common TTS infrastructure for PodForger TTS services.

This package provides shared components for TTS workers including:
- Database connection management
- Base job processor and worker classes
- Health check endpoints
- Job models
"""

from tts_common.db.database import Database
from tts_common.models.job import TTSJob
from tts_common.worker.base_processor import BaseJobProcessor
from tts_common.worker.base_worker import BaseJobWorker
from tts_common.api.health import create_health_router

__version__ = "1.0.0"

__all__ = [
    "Database",
    "TTSJob",
    "BaseJobProcessor",
    "BaseJobWorker",
    "create_health_router",
]
