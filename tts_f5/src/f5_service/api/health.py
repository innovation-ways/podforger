"""
Health check endpoints for F5-TTS service.

Provides health, readiness, and voice listing endpoints.
"""

from datetime import datetime, timezone
from typing import Any

import structlog
from fastapi import APIRouter, Response

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/api", tags=["health"])

# Global state for worker reference
_worker_state: dict[str, Any] = {
    "worker": None,
    "start_time": None,
}


def set_worker(worker: Any) -> None:
    """Set worker reference for health checks."""
    _worker_state["worker"] = worker
    _worker_state["start_time"] = datetime.now(timezone.utc)


@router.get("/health")
async def health_check() -> dict[str, Any]:
    """
    Health check endpoint.

    Returns:
        Health status with GPU and model information
    """
    worker = _worker_state.get("worker")
    start_time = _worker_state.get("start_time")

    # Basic health info
    health: dict[str, Any] = {
        "status": "healthy",
        "service": "f5-tts",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }

    # Add uptime if available
    if start_time:
        uptime = (datetime.now(timezone.utc) - start_time).total_seconds()
        health["uptime_seconds"] = round(uptime, 1)

    # Check GPU status
    try:
        import torch

        if torch.cuda.is_available():
            health["gpu"] = {
                "available": True,
                "device_name": torch.cuda.get_device_name(0),
                "memory_allocated_mb": round(torch.cuda.memory_allocated() / 1024 / 1024, 1),
                "memory_reserved_mb": round(torch.cuda.memory_reserved() / 1024 / 1024, 1),
            }
        else:
            health["gpu"] = {"available": False, "reason": "CUDA not available"}
    except ImportError:
        health["gpu"] = {"available": False, "reason": "PyTorch not installed"}
    except Exception as e:
        health["gpu"] = {"available": False, "reason": str(e)}

    # Check model status
    if worker and hasattr(worker, "f5_client") and worker.f5_client:
        client = worker.f5_client
        health["model"] = {
            "loaded": client.is_ready,
            "voices_available": len(client.available_voices),
            "voice_ids": client.available_voices,
        }
    else:
        health["model"] = {"loaded": False}

    return health


@router.get("/ready")
async def readiness_check(response: Response) -> dict[str, Any]:
    """
    Readiness check endpoint.

    Returns 503 if service is not ready to process requests.
    """
    worker = _worker_state.get("worker")

    if not worker:
        response.status_code = 503
        return {"ready": False, "reason": "Worker not initialized"}

    if not hasattr(worker, "f5_client") or not worker.f5_client:
        response.status_code = 503
        return {"ready": False, "reason": "F5 client not initialized"}

    if not worker.f5_client.is_ready:
        response.status_code = 503
        return {"ready": False, "reason": "Model not loaded"}

    return {
        "ready": True,
        "provider": "f5",
        "voices_loaded": len(worker.f5_client.available_voices),
    }


@router.get("/voices")
async def list_voices() -> dict[str, Any]:
    """
    List available voices.

    Returns:
        List of voice IDs with their transcription status
    """
    worker = _worker_state.get("worker")

    if not worker or not hasattr(worker, "f5_client") or not worker.f5_client:
        return {"voices": [], "error": "F5 client not initialized"}

    client = worker.f5_client
    voices = []

    for voice_id in client.available_voices:
        ref_audio, ref_text = client.voice_refs.get(voice_id, ("", ""))
        voices.append({
            "voice_id": voice_id,
            "has_transcription": bool(ref_text),
            "transcription_preview": ref_text[:50] + "..." if len(ref_text) > 50 else ref_text,
        })

    return {
        "voices": voices,
        "count": len(voices),
    }


@router.get("/info")
async def service_info() -> dict[str, Any]:
    """
    Service information endpoint.

    Returns:
        Service configuration and capabilities
    """
    from f5_service.config.settings import get_settings

    settings = get_settings()

    return {
        "service": "f5-tts",
        "version": "1.0.0",
        "provider": "f5",
        "capabilities": {
            "voice_cloning": True,
            "multilingual": True,
            "max_chunk_seconds": 30,
            "sample_rate": 24000,
        },
        "configuration": {
            "nfe_step": settings.nfe_step,
            "cfg_strength": settings.cfg_strength,
            "speed": settings.speed,
            "device": settings.device,
            "target_loudness_lufs": settings.target_loudness_lufs,
        },
    }
