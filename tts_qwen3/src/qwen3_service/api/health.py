"""
Health endpoints for Qwen3 TTS service.

Uses create_health_router from tts_common for consistent health checks
with additional Qwen3-specific endpoints.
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
    service_name="qwen3-tts",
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

    Returns service status including model variant and GPU info.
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
        "service": "qwen3-tts",
        "model_variant": status.get("model_variant", "unknown"),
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
        elif not _worker:
            detail = "Worker not initialized"
        raise HTTPException(status_code=503, detail=detail)

    return {
        "status": "ready",
        "service": "qwen3-tts",
    }


@router.get("/speakers")
async def list_speakers() -> dict[str, Any]:
    """
    List available speakers for CustomVoice variant.

    Returns list of preset speaker names with their descriptions.
    """
    if not _client:
        raise HTTPException(status_code=503, detail="Client not initialized")

    from qwen3_service.core.qwen3_client import VOICE_INSTRUCTIONS

    return {
        "speakers": _client.available_speakers,
        "count": len(_client.available_speakers),
        "descriptions": VOICE_INSTRUCTIONS,
        "model_variant": _client.model_variant,
    }


@router.get("/voices")
async def list_cached_voices() -> dict[str, Any]:
    """
    List cached voice prompts (for Base variant).

    Returns list of voice IDs currently cached for voice cloning.
    """
    if not _client:
        raise HTTPException(status_code=503, detail="Client not initialized")

    return {
        "cached_voices": _client.cached_voices,
        "count": len(_client.cached_voices),
        "note": "Voices are cached per-job for Base variant. "
        "CustomVoice uses preset speakers instead.",
    }
