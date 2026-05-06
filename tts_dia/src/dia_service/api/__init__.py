"""API module for Dia TTS service."""

from dia_service.api.health import router as health_router

__all__ = ["health_router"]
