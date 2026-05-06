"""Worker module for TTS services."""

from tts_common.worker.base_processor import BaseJobProcessor
from tts_common.worker.base_worker import BaseJobWorker

__all__ = ["BaseJobProcessor", "BaseJobWorker"]
