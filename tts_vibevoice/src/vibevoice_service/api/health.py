"""
Health and readiness check endpoints for VibeVoice TTS service.

Provides endpoints for container orchestration health checks.
"""

from typing import Any, Callable, Optional

from fastapi import APIRouter, HTTPException

# Global references (set by main.py)
_worker: Any = None


def set_worker(worker: Any) -> None:
    """Set global worker reference."""
    global _worker
    _worker = worker


def create_health_router() -> APIRouter:
    """
    Create health check router for VibeVoice TTS service.

    Returns:
        Configured APIRouter with health endpoints
    """
    router = APIRouter(prefix="/api", tags=["health"])

    @router.get("/health")
    async def health_check() -> dict[str, Any]:
        """
        Health check endpoint.

        Returns:
            Health status with model and GPU info
        """
        if _worker:
            status = _worker.get_status()
            return {
                "status": "healthy",
                "service": "vibevoice-tts",
                **status,
            }

        return {
            "status": "starting",
            "service": "vibevoice-tts",
            "message": "Worker not yet initialized",
        }

    @router.get("/ready")
    async def readiness_check() -> dict[str, Any]:
        """
        Readiness check endpoint.

        Returns 503 if not ready to process jobs.
        """
        if not _worker:
            raise HTTPException(status_code=503, detail="Worker not initialized")

        if not _worker.is_ready:
            raise HTTPException(status_code=503, detail="Worker not ready")

        return {
            "status": "ready",
            "service": "vibevoice-tts",
            "worker_id": _worker.worker_id,
        }

    @router.get("/voices")
    async def list_voices() -> dict[str, Any]:
        """List cached voices."""
        if not _worker or not _worker.client:
            raise HTTPException(status_code=503, detail="Client not initialized")

        return {
            "voices": _worker.client.cached_voices,
            "count": len(_worker.client.cached_voices),
        }

    return router
