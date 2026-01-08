"""
Health check endpoints for Fish Speech service.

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
        "service": "fish-speech",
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
    if worker and hasattr(worker, "fish_client") and worker.fish_client:
        client = worker.fish_client
        health["model"] = {
            "loaded": client.is_ready,
            "compiled": client.is_compiled,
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

    if not hasattr(worker, "fish_client") or not worker.fish_client:
        response.status_code = 503
        return {"ready": False, "reason": "Fish Speech client not initialized"}

    if not worker.fish_client.is_ready:
        response.status_code = 503
        return {"ready": False, "reason": "Model not loaded"}

    return {
        "ready": True,
        "provider": "fish_speech",
        "compiled": worker.fish_client.is_compiled,
        "voices_loaded": len(worker.fish_client.available_voices),
    }


@router.get("/voices")
async def list_voices() -> dict[str, Any]:
    """
    List available voices.

    Returns:
        List of voice IDs with their transcription status
    """
    worker = _worker_state.get("worker")

    if not worker or not hasattr(worker, "fish_client") or not worker.fish_client:
        return {"voices": [], "error": "Fish Speech client not initialized"}

    client = worker.fish_client
    voices = []

    for voice_id in client.available_voices:
        ref_audio, ref_text, ref_tokens = client.voice_refs.get(voice_id, ("", "", None))
        voices.append({
            "voice_id": voice_id,
            "has_transcription": bool(ref_text),
            "transcription_preview": ref_text[:50] + "..." if len(ref_text) > 50 else ref_text,
            "pre_encoded": ref_tokens is not None,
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
    from fish_service.config.settings import get_settings

    settings = get_settings()
    worker = _worker_state.get("worker")

    is_compiled = False
    if worker and hasattr(worker, "fish_client") and worker.fish_client:
        is_compiled = worker.fish_client.is_compiled

    return {
        "service": "fish-speech",
        "version": "1.0.0",
        "provider": "fish_speech",
        "capabilities": {
            "voice_cloning": True,
            "multilingual": True,
            "languages": ["en", "zh", "ja", "ko", "fr", "de", "es", "it", "pt", "ru", "ar", "th", "vi"],
            "max_chunk_seconds": 60,  # Fish Speech handles longer segments
            "sample_rate": 44100,
        },
        "configuration": {
            "compile_mode": settings.compile,
            "is_compiled": is_compiled,
            "top_p": settings.top_p,
            "temperature": settings.temperature,
            "repetition_penalty": settings.repetition_penalty,
            "device": settings.device,
            "target_loudness_lufs": settings.target_loudness_lufs,
        },
        "performance": {
            "standard_rtf": 0.14,
            "accelerated_rtf": 0.07,
            "mode": "accelerated" if is_compiled else "standard",
        },
    }
