"""
Main entry point for VibeVoice TTS service.

Combines FastAPI server with worker in a single process.
"""

import asyncio
import logging
from contextlib import asynccontextmanager
from typing import Optional

import uvicorn
from fastapi import FastAPI

from vibevoice_service.api.health import create_health_router, set_worker
from vibevoice_service.config.settings import get_settings
from vibevoice_service.worker.job_worker import VibeVoiceJobWorker

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)

logger = logging.getLogger(__name__)

# Global worker instance
worker: Optional[VibeVoiceJobWorker] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    global worker

    # Startup
    logger.info("Starting VibeVoice TTS service...")

    settings = get_settings()

    worker = VibeVoiceJobWorker(
        database_url=settings.DATABASE_URL,
        output_dir=str(settings.OUTPUT_DIR),
        models_dir=str(settings.MODELS_DIR),
        voices_dir=str(settings.VOICES_DIR),
        poll_interval=settings.POLL_INTERVAL_SECONDS,
        heartbeat_interval=settings.HEARTBEAT_INTERVAL_SECONDS,
        inference_steps=settings.INFERENCE_STEPS,
        device=settings.GPU_DEVICE,
    )

    await worker.initialize()

    # Set reference for health endpoints
    set_worker(worker)

    # Start worker in background
    worker_task = asyncio.create_task(worker.start())

    logger.info("VibeVoice TTS service ready")

    yield

    # Shutdown
    logger.info("Shutting down VibeVoice TTS service...")
    worker._handle_shutdown()
    await worker_task
    await worker.shutdown()
    logger.info("VibeVoice TTS service stopped")


def create_app() -> FastAPI:
    """Create FastAPI application."""
    app = FastAPI(
        title="VibeVoice TTS Service",
        description="TTS service for PodForger using VibeVoice model",
        version="1.0.0",
        lifespan=lifespan,
    )

    # Include health router
    health_router = create_health_router()
    app.include_router(health_router)

    return app


# Create app instance
app = create_app()


def main() -> None:
    """Run the service."""
    settings = get_settings()

    uvicorn.run(
        "vibevoice_service.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=False,
    )


if __name__ == "__main__":
    main()
