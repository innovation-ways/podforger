"""
Health and readiness check endpoints.

Provides endpoints for container orchestration health checks.
"""

from typing import Any

from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/api", tags=["health"])

# Global references (set by main.py)
_client: Any = None
_worker: Any = None


def set_client(client: Any) -> None:
    """Set global client reference."""
    global _client
    _client = client


def set_worker(worker: Any) -> None:
    """Set global worker reference."""
    global _worker
    _worker = worker


@router.get("/health")
async def health_check() -> dict:
    """
    Health check endpoint.

    Returns:
        Health status with model and GPU info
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

    return {
        "status": "healthy",
        "model_loaded": _client is not None and _client.model is not None,
        "voices_cached": len(_client.voice_cache) if _client else 0,
        "gpu_available": gpu_available,
        "gpu_memory_used_mb": round(gpu_memory_mb, 2),
        "worker_id": _worker.worker_id if _worker else None,
    }


@router.get("/ready")
async def readiness_check() -> dict:
    """
    Readiness check endpoint.

    Returns 503 if not ready to process jobs.
    """
    if not _client or not _client.model:
        raise HTTPException(status_code=503, detail="Model not loaded")
    if not _client.voice_cache:
        raise HTTPException(status_code=503, detail="Voices not cached")
    if not _worker:
        raise HTTPException(status_code=503, detail="Worker not initialized")

    return {"ready": True}


@router.get("/voices")
async def list_voices() -> dict:
    """List cached voices."""
    if not _client:
        raise HTTPException(status_code=503, detail="Client not initialized")

    return {
        "voices": _client.cached_voices,
        "count": len(_client.cached_voices),
    }
