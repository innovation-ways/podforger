"""
Main entry point for Chatterbox Turbo TTS service.

Combines FastAPI server with worker in a single process.
"""

import asyncio
import logging
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI

from chatterbox_turbo_service.api import health
from chatterbox_turbo_service.config.settings import get_settings
from chatterbox_turbo_service.worker.job_worker import ChatterboxTurboJobWorker

logger = logging.getLogger(__name__)

# Global worker instance
worker: ChatterboxTurboJobWorker | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    global worker

    # Startup
    logger.info("Starting Chatterbox Turbo TTS service...")

    worker = ChatterboxTurboJobWorker()
    await worker.initialize()

    # Set references for health endpoints
    health.set_client(worker.client)
    health.set_worker(worker)

    # Start worker in background
    worker_task = asyncio.create_task(worker.start())

    logger.info("Chatterbox Turbo TTS service ready")

    yield

    # Shutdown
    logger.info("Shutting down Chatterbox Turbo TTS service...")
    worker._handle_shutdown()
    await worker_task
    await worker.shutdown()
    logger.info("Chatterbox Turbo TTS service stopped")


def create_app() -> FastAPI:
    """Create FastAPI application."""
    app = FastAPI(
        title="Chatterbox Turbo TTS Service",
        description="TTS service for PodForger using Chatterbox Turbo model (6x faster)",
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
        "chatterbox_turbo_service.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=False,
    )


if __name__ == "__main__":
    main()
