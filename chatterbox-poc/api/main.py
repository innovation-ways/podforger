"""
Chatterbox TTS POC - FastAPI Application

Multi-speaker podcast generation with voice caching and monitoring.
"""
import logging
import os
from pathlib import Path
from contextlib import asynccontextmanager

import torch
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from .routes.tts import router as tts_router
from .services.chatterbox_service import init_service

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Configuration
VOICES_DIR = Path(os.getenv("VOICES_DIR", "voices"))
OUTPUT_DIR = Path(os.getenv("OUTPUT_DIR", "output"))
DEVICE = os.getenv("DEVICE", "cuda" if torch.cuda.is_available() else "cpu")
HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", "8000"))


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan - initialize model and cache voices on startup."""
    logger.info("=" * 60)
    logger.info("Starting Chatterbox TTS POC")
    logger.info("=" * 60)
    logger.info(f"Device: {DEVICE}")
    logger.info(f"Voices directory: {VOICES_DIR}")
    logger.info(f"Output directory: {OUTPUT_DIR}")

    # Ensure directories exist
    VOICES_DIR.mkdir(exist_ok=True)
    OUTPUT_DIR.mkdir(exist_ok=True)

    # Initialize service (loads model and pre-caches voices)
    try:
        service = init_service(VOICES_DIR, DEVICE)
        logger.info(f"Service initialized with {len(service.cached_voices)} cached voice(s)")
    except Exception as e:
        logger.error(f"Failed to initialize service: {e}")
        raise

    logger.info("=" * 60)
    logger.info(f"Server ready at http://{HOST}:{PORT}")
    logger.info("=" * 60)

    yield

    # Cleanup on shutdown
    logger.info("Shutting down...")


# Create FastAPI app
app = FastAPI(
    title="Chatterbox TTS POC",
    description="Multi-speaker podcast generation with voice caching",
    version="0.1.0",
    lifespan=lifespan
)

# Include API routes
app.include_router(tts_router)

# Mount frontend static files
FRONTEND_DIR = Path(__file__).parent.parent / "frontend"
if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")


@app.get("/")
async def root():
    """Serve the frontend."""
    index_path = FRONTEND_DIR / "index.html"
    if index_path.exists():
        return FileResponse(str(index_path))
    return {"message": "Chatterbox TTS POC API", "docs": "/docs"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "api.main:app",
        host=HOST,
        port=PORT,
        reload=False,
        log_level="info"
    )
