"""Core module for Dia TTS service."""

from dia_service.core.dia_client import DiaClient, GenerationResult
from dia_service.core.audio_processor import AudioProcessor
from dia_service.core.script_parser import ScriptParser, ScriptParserError

__all__ = [
    "DiaClient",
    "GenerationResult",
    "AudioProcessor",
    "ScriptParser",
    "ScriptParserError",
]
