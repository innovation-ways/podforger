"""
Main entry point for Qwen3 TTS service.

Combines FastAPI server with worker in a single process.
"""

import asyncio
import logging
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI

from qwen3_service.api import health
from qwen3_service.config.settings import get_settings
from qwen3_service.worker.job_worker import Qwen3JobWorker

logger = logging.getLogger(__name__)

# Global worker instance
worker: Qwen3JobWorker | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    global worker

    # Startup
    logger.info("Starting Qwen3 TTS service...")

    worker = Qwen3JobWorker()
    await worker.initialize()

    # Set references for health endpoints
    health.set_client(worker.client)
    health.set_worker(worker)

    # Start worker in background
    worker_task = asyncio.create_task(worker.start())

    logger.info("Qwen3 TTS service ready")

    yield

    # Shutdown
    logger.info("Shutting down Qwen3 TTS service...")
    worker._handle_shutdown()
    await worker_task
    await worker.shutdown()
    logger.info("Qwen3 TTS service stopped")


def create_app() -> FastAPI:
    """Create FastAPI application."""
    settings = get_settings()

    app = FastAPI(
        title="Qwen3 TTS Service",
        description=f"TTS service for PodForger using Qwen3-TTS-{settings.QWEN3_MODEL_VARIANT} model",
        version="1.0.0",
        lifespan=lifespan,
    )

    # Include routers
    app.include_router(health.router)

    return app


# Create app instance
app = create_app()


def main() -> None:
    """Run the service."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )

    settings = get_settings()

    uvicorn.run(
        "qwen3_service.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=False,
    )


if __name__ == "__main__":
    main()
