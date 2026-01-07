"""
Health endpoints for Chatterbox Turbo service.

Uses create_health_router from tts_common for consistent health checks
with additional Chatterbox Turbo-specific endpoints.
"""

from typing import Any, Optional

from fastapi import APIRouter, HTTPException

from tts_common.api.health import create_health_router

# Global references (set by main.py during startup)
_client: Any = None
_worker: Any = None


def set_client(client: Any) -> None:
    """Set global client reference for health checks."""
    global _client
    _client = client


def set_worker(worker: Any) -> None:
    """Set global worker reference for health checks."""
    global _worker
    _worker = worker


def _check_ready() -> bool:
    """Check if service is ready to process jobs."""
    return _worker is not None and _worker.is_ready


def _get_status() -> dict[str, Any]:
    """Get service status details."""
    if _worker:
        return _worker.get_status()
    return {"status": "not_initialized"}


# Create base router using tts_common factory
# This provides /health and /ready endpoints
_base_router = create_health_router(
    service_name="chatterbox-turbo-tts",
    check_ready=_check_ready,
    get_status=_get_status,
)

# Create our router and include base routes
router = APIRouter(prefix="/api", tags=["health"])


# Include all routes from base router
@router.get("/health")
async def health_check() -> dict[str, Any]:
    """
    Health check endpoint.

    Returns service status including model and GPU info.
    """
    gpu_memory_mb = 0.0
    gpu_available = False

    try:
        import torch
        gpu_available = torch.cuda.is_available()
        if gpu_available:
            gpu_memory_mb = torch.cuda.memory_allocated() / 1024 / 1024
    except ImportError:
        pass

    status = _get_status()
    return {
        "status": "healthy",
        "service": "chatterbox-turbo-tts",
        "model_variant": "turbo",
        "gpu_available": gpu_available,
        "gpu_memory_used_mb": round(gpu_memory_mb, 2),
        **status,
    }


@router.get("/ready")
async def readiness_check() -> dict[str, Any]:
    """
    Readiness check endpoint.

    Returns 503 if not ready to process jobs.
    """
    if not _check_ready():
        detail = "Service not ready"
        if not _client or not _client.model:
            detail = "Model not loaded"
        elif not _client.voice_cache:
            detail = "Voices not cached"
        elif not _worker:
            detail = "Worker not initialized"
        raise HTTPException(status_code=503, detail=detail)

    return {
        "status": "ready",
        "service": "chatterbox-turbo-tts",
    }


@router.get("/voices")
async def list_voices() -> dict[str, Any]:
    """
    List cached voices.

    Returns list of voice IDs available for TTS generation.
    """
    if not _client:
        raise HTTPException(status_code=503, detail="Client not initialized")

    return {
        "voices": _client.cached_voices,
        "count": len(_client.cached_voices),
    }
