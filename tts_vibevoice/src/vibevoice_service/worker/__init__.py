"""Worker module for VibeVoice TTS service."""

from vibevoice_service.worker.job_processor import VibeVoiceJobProcessor
from vibevoice_service.worker.job_worker import VibeVoiceJobWorker

__all__ = ["VibeVoiceJobProcessor", "VibeVoiceJobWorker"]
