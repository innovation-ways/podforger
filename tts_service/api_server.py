"""
FastAPI HTTP Server for TTS Service

Provides HTTP API for async TTS job management (DD-16).

DD-F007 Phase 1: API server does NOT load TTS model to save 7GB VRAM.
Only the worker loads the model. This prevents dual model loading bug.

Architecture:
  - API Server: Job management only (no model loading)
  - Worker: TTS model loading and audio generation
  - VRAM: 7GB (worker only) instead of 14GB (both)
"""

import os
import uvicorn
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import structlog

from tts_service.core.vibevoice_client import VibeVoiceClient
from tts_service.config.settings import get_settings
from tts_service.api.tts_jobs import router as tts_jobs_router, initialize_tts_jobs_api, shutdown_tts_jobs_api

logger = structlog.get_logger()
settings = get_settings()

app = FastAPI(
    title="TTS Service API",
    description="VibeVoice TTS generation service with async job management (DD-16)",
    version="2.0.0",
)

# Include TTS jobs router (DD-16 async job pattern)
app.include_router(tts_jobs_router, prefix="/api/v1/tts")

# Global TTS client (initialized on startup)
tts_client: VibeVoiceClient | None = None


class GenerateRequest(BaseModel):
    """TTS generation request (single speaker)"""
    text: str
    voice_file: str
    language: str = "en"


class GenerateMultiSpeakerRequest(BaseModel):
    """TTS generation request (multi-speaker)"""
    text: str  # Script with "Speaker 0:", "Speaker 1:" markers
    voice_files: list[str]  # Ordered list of voice files
    language: str = "en"


class GenerateResponse(BaseModel):
    """TTS generation response"""
    audio: str  # Hex-encoded WAV data


@app.on_event("startup")
async def startup():
    """
    Initialize API server (database only - NO model loading).

    DD-F007 Phase 1: API server does NOT load VibeVoice model to save 7GB VRAM.
    Only the worker loads the model. This prevents dual model loading bug.

    Before fix: API server + worker = 14GB VRAM
    After fix: Worker only = 7GB VRAM
    """
    global tts_client

    # DD-F007: API server should NOT load TTS model
    # Worker handles all TTS generation
    tts_client = None

    logger.info(
        "api_server_starting",
        note="TTS model NOT loaded (worker handles generation - DD-F007)"
    )

    # Initialize TTS jobs API (DD-16 async job pattern)
    await initialize_tts_jobs_api()
    logger.info("tts_jobs_api_initialized")


@app.on_event("shutdown")
async def shutdown():
    """Shutdown TTS jobs API"""
    await shutdown_tts_jobs_api()
    logger.info("tts_service_shutdown")


@app.get("/health")
async def health_check():
    """
    Health check endpoint

    DD-F007 Phase 1: API server no longer loads TTS model.
    Health check verifies API server is operational for job management.
    Worker handles TTS generation and model loading.
    """
    return {
        "status": "healthy",
        "service": "TTS API Server",
        "version": "2.0.0",
        "dd_f007_phase1": "Model NOT loaded (worker handles generation)",
        "async_jobs": "enabled"
    }


@app.post("/generate", deprecated=True)
async def generate_audio(request: GenerateRequest):
    """
    Generate audio from text using voice cloning

    **DEPRECATED**: This endpoint is deprecated. Use POST /api/v1/tts/jobs instead.

    This endpoint has been removed in DD-F007 Phase 1 to save 7GB VRAM.
    The API server no longer loads the TTS model - only the worker does.

    Use the async job pattern instead:
        POST /api/v1/tts/jobs - Submit job
        GET /api/v1/tts/jobs/{job_id} - Check status
    """
    raise HTTPException(
        status_code=410,  # Gone
        detail="This endpoint is deprecated. Use POST /api/v1/tts/jobs instead for async job submission."
    )


@app.post("/generate_multi_speaker", deprecated=True)
async def generate_audio_multi_speaker(request: GenerateMultiSpeakerRequest):
    """
    Generate audio from multi-speaker text using voice cloning

    **DEPRECATED**: This endpoint is deprecated. Use POST /api/v1/tts/jobs instead.

    This endpoint has been removed in DD-F007 Phase 1 to save 7GB VRAM.
    The API server no longer loads the TTS model - only the worker does.

    Use the async job pattern instead:
        POST /api/v1/tts/jobs - Submit multi-speaker job
        GET /api/v1/tts/jobs/{job_id} - Check status
    """
    raise HTTPException(
        status_code=410,  # Gone
        detail="This endpoint is deprecated. Use POST /api/v1/tts/jobs instead for async job submission."
    )


if __name__ == "__main__":
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=5000,
        log_level="info"
    )
