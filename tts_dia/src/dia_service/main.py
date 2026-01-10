"""
Dia 1.6B Service Main Entry Point.

Runs both the FastAPI health server and the job worker concurrently.
"""

import asyncio
import logging
import sys

import structlog
import uvicorn
from fastapi import FastAPI

from dia_service.api.health import router as health_router, set_worker
from dia_service.config.settings import get_settings
from dia_service.worker.job_worker import DiaJobWorker

# Configure stdlib logging FIRST (required for structlog's filter_by_level)
logging.basicConfig(
    level=logging.INFO,
    stream=sys.stdout,
    format="%(message)s",
)

# Configure structlog
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.processors.JSONRenderer(),
    ],
    wrapper_class=structlog.stdlib.BoundLogger,
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger(__name__)

# Create FastAPI app
app = FastAPI(
    title="Dia 1.6B Service",
    description="Dia 1.6B Text-to-Speech Service for PodForger",
    version="1.0.0",
)

app.include_router(health_router)


async def run_api_server(host: str, port: int) -> None:
    """Run the FastAPI server."""
    config = uvicorn.Config(
        app=app,
        host=host,
        port=port,
        log_level="info",
        access_log=False,
    )
    server = uvicorn.Server(config)
    await server.serve()


async def run_worker(worker: DiaJobWorker) -> None:
    """Run the job worker."""
    try:
        await worker.initialize()
        set_worker(worker)
        await worker.start()
    finally:
        await worker.shutdown()


async def main() -> None:
    """Main entry point running API and worker concurrently."""
    settings = get_settings()

    logger.info(
        "dia_service_starting",
        host=settings.host,
        port=settings.port,
        device=settings.device,
        use_torch_compile=settings.use_torch_compile,
        voices_dir=str(settings.voices_dir),
        output_dir=str(settings.output_dir),
    )

    # Create worker
    worker = DiaJobWorker(
        database_url=settings.database_url,
        output_dir=str(settings.output_dir),
        voices_dir=str(settings.voices_dir),
        heartbeat_interval=settings.heartbeat_interval_seconds,
        poll_interval=settings.poll_interval_seconds,
        device=settings.device,
        use_torch_compile=settings.use_torch_compile,
        max_new_tokens=settings.max_new_tokens,
        guidance_scale=settings.guidance_scale,
        temperature=settings.temperature,
        top_p=settings.top_p,
        top_k=settings.top_k,
        target_loudness_lufs=settings.target_loudness_lufs,
        target_sample_rate=settings.target_sample_rate,
        models_dir=str(settings.models_dir) if settings.models_dir.exists() else None,
    )

    # Run API server and worker concurrently
    try:
        await asyncio.gather(
            run_api_server(settings.host, settings.port),
            run_worker(worker),
        )
    except Exception as e:
        logger.exception("dia_service_error", error=str(e))
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
