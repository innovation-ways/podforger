"""API module for VibeVoice TTS service."""

from vibevoice_service.api.health import create_health_router, set_worker

__all__ = ["create_health_router", "set_worker"]
