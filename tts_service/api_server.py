"""
FastAPI HTTP Server for TTS Service

Provides HTTP API for VibeVoice TTS generation.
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


def _check_flash_attention():
    """
    Check if Flash Attention is installed and print warning if not.

    Flash Attention provides 3-4x faster TTS generation. For production
    environments, rebuild with INSTALL_FLASH_ATTN=true in docker-compose.yml.
    """
    try:
        import flash_attn
        logger.info("flash_attention_available", version=flash_attn.__version__)
    except ImportError:
        # Print prominent warning to stdout (visible in docker logs)
        print("\n" + "="*80)
        print("⚠️  WARNING: Flash Attention is NOT installed!")
        print("="*80)
        print("TTS generation will be 3-4x SLOWER than production configuration.")
        print("")
        print("For production/test environments with 16GB+ RAM:")
        print("  1. Set INSTALL_FLASH_ATTN=true in tts_service/.env")
        print("  2. Rebuild: docker-compose build --no-cache")
        print("  3. Compilation takes 10-15 minutes")
        print("")
        print("See tts_service/FLASH_ATTN_SETUP.md for detailed instructions.")
        print("="*80 + "\n")

        logger.warning("flash_attention_disabled",
                      performance_impact="3-4x slower TTS generation",
                      solution="Set INSTALL_FLASH_ATTN=true for production")


@app.on_event("startup")
async def startup():
    """Initialize TTS client and database on startup"""
    global tts_client

    # Check if Flash Attention is installed and warn if not
    _check_flash_attention()

    logger.info("initializing_tts_client",
                models_dir=settings.MODELS_DIR,
                voices_dir=settings.VOICES_DIR)

    tts_client = VibeVoiceClient(
        models_dir=settings.MODELS_DIR,
        voices_dir=settings.VOICES_DIR,
        inference_steps=settings.INFERENCE_STEPS
    )

    await tts_client.initialize()
    logger.info("tts_client_ready")

    # Initialize TTS jobs API (DD-16)
    await initialize_tts_jobs_api()
    logger.info("tts_jobs_api_initialized")


@app.on_event("shutdown")
async def shutdown():
    """Shutdown TTS jobs API"""
    await shutdown_tts_jobs_api()
    logger.info("tts_service_shutdown")


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    if tts_client is None or not tts_client.is_initialized:
        raise HTTPException(status_code=503, detail="TTS client not initialized")

    return {
        "status": "healthy",
        "available_voices": len(tts_client.available_voices),
        "device": tts_client.device
    }


@app.post("/generate", response_model=GenerateResponse, deprecated=True)
async def generate_audio(request: GenerateRequest):
    """
    Generate audio from text using voice cloning

    **DEPRECATED**: This endpoint is deprecated in favor of async job pattern.
    Use POST /api/v1/tts/jobs instead for non-blocking job submission.
    """
    if tts_client is None or not tts_client.is_initialized:
        raise HTTPException(status_code=503, detail="TTS client not initialized")

    try:
        logger.info("api_generate_request",
                    text_length=len(request.text),
                    voice_file=request.voice_file,
                    language=request.language)

        # Generate audio
        audio_path, metadata = await tts_client.generate(
            script=request.text,
            voice_files=[request.voice_file],
            num_speakers=1,
            output_dir="/tmp"
        )

        # Read audio file
        with open(audio_path, "rb") as f:
            audio_data = f.read()

        # Convert to hex for JSON response
        audio_hex = audio_data.hex()

        logger.info("api_generate_success",
                    audio_size_bytes=len(audio_data),
                    duration=metadata["duration"])

        return GenerateResponse(audio=audio_hex)

    except ValueError as e:
        logger.error("api_generate_validation_error", error=str(e))
        raise HTTPException(status_code=400, detail=str(e))

    except Exception as e:
        logger.error("api_generate_error", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/generate_multi_speaker", response_model=GenerateResponse, deprecated=True)
async def generate_audio_multi_speaker(request: GenerateMultiSpeakerRequest):
    """
    Generate audio from multi-speaker text using voice cloning

    **DEPRECATED**: This endpoint is deprecated in favor of async job pattern.
    Use POST /api/v1/tts/jobs instead for non-blocking job submission.
    """
    if tts_client is None or not tts_client.is_initialized:
        raise HTTPException(status_code=503, detail="TTS client not initialized")

    try:
        logger.info("api_generate_multispeaker_request",
                    text_length=len(request.text),
                    num_speakers=len(request.voice_files),
                    voice_files=request.voice_files,
                    language=request.language)

        # Generate audio with multi-speaker support
        audio_path, metadata = await tts_client.generate(
            script=request.text,
            voice_files=request.voice_files,
            num_speakers=len(request.voice_files),
            output_dir="/tmp"
        )

        # Read audio file
        with open(audio_path, "rb") as f:
            audio_data = f.read()

        # Convert to hex for JSON response
        audio_hex = audio_data.hex()

        logger.info("api_generate_multispeaker_success",
                    audio_size_bytes=len(audio_data),
                    duration=metadata["duration"],
                    num_speakers=len(request.voice_files))

        return GenerateResponse(audio=audio_hex)

    except ValueError as e:
        logger.error("api_generate_multispeaker_validation_error", error=str(e))
        raise HTTPException(status_code=400, detail=str(e))

    except Exception as e:
        logger.error("api_generate_multispeaker_error", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=5000,
        log_level="info"
    )
