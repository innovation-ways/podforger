"""
Main entry point for Chatterbox TTS service.

Combines FastAPI server with worker in a single process.
"""

import asyncio
import logging
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI

from chatterbox_service.api import health
from chatterbox_service.config.settings import get_settings
from chatterbox_service.worker.job_worker import ChatterboxJobWorker

logger = logging.getLogger(__name__)

# Global worker instance
worker: ChatterboxJobWorker | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    global worker

    # Startup
    logger.info("Starting Chatterbox TTS service...")

    worker = ChatterboxJobWorker()
    await worker.initialize()

    # Set references for health endpoints
    health.set_client(worker.client)
    health.set_worker(worker)

    # Start worker in background
    worker_task = asyncio.create_task(worker.start())

    logger.info("Chatterbox TTS service ready")

    yield

    # Shutdown
    logger.info("Shutting down Chatterbox TTS service...")
    worker._handle_shutdown()
    await worker_task
    await worker.shutdown()
    logger.info("Chatterbox TTS service stopped")


def create_app() -> FastAPI:
    """Create FastAPI application."""
    app = FastAPI(
        title="Chatterbox TTS Service",
        description="TTS service for PodForger using Chatterbox model",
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
        "chatterbox_service.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=False,
    )


if __name__ == "__main__":
    main()
