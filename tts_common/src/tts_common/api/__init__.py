"""API module for TTS services."""

from tts_common.api.health import create_health_router

__all__ = ["create_health_router"]
