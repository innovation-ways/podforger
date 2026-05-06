"""Core module containing TTS client and audio processing."""

from chatterbox_turbo_service.core.audio_processor import AudioProcessor, AudioProcessorError
from chatterbox_turbo_service.core.chatterbox_turbo_client import ChatterboxTurboClient
from chatterbox_turbo_service.core.script_parser import ScriptParser, ScriptParserError

__all__ = [
    "AudioProcessor",
    "AudioProcessorError",
    "ChatterboxTurboClient",
    "ScriptParser",
    "ScriptParserError",
]
