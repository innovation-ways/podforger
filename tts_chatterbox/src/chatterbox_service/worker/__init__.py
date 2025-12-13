"""Worker module for Chatterbox TTS service."""

from chatterbox_service.worker.job_processor import ChatterboxJobProcessor
from chatterbox_service.worker.job_worker import ChatterboxJobWorker

# Re-export TTSJob from tts_common for backwards compatibility
from tts_common.models import TTSJob

# Backwards compatibility aliases
JobProcessor = ChatterboxJobProcessor
JobWorker = ChatterboxJobWorker

__all__ = [
    "ChatterboxJobProcessor",
    "ChatterboxJobWorker",
    "TTSJob",
    # Backwards compatibility
    "JobProcessor",
    "JobWorker",
]
