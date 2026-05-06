"""Worker module for Dia TTS service."""

from dia_service.worker.job_processor import DiaJobProcessor
from dia_service.worker.job_worker import DiaJobWorker

__all__ = ["DiaJobProcessor", "DiaJobWorker"]
