"""
PodForger FastAPI application entry point.

This is the main application file that initializes FastAPI and configures middleware.
"""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, cast

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from sqlalchemy.exc import IntegrityError

from app.api import admin
from app.api.error_handlers import duplicate_email_handler
from app.api.routes import auth, users
from app.api.v1 import (
    admin_schedules,
    articles,
    audio,
    billing,
    casters,
    content_areas,
    episodes,
    feedback,
    llm_configs,
    notifications,
    podcast_schedules,
    podcast_wizard,
    podcasts,
    podcasts_f004,
    podcasts_f058,
    pricing,
    public_podcasts,
    quota,
    rss_sources,
    schedule_history,
    subscriptions,
    tiers,
    topics,
    usage,
    user_podcasts,
    webhooks,
)
from app.api.v1.admin import analytics as admin_analytics
from app.api.v1.admin import audit_security, launch_processes, task_queue
from app.api.v1.admin import casters as admin_casters
from app.api.v1.admin import dashboard as admin_dashboard
from app.api.v1.admin import episodes as admin_episodes
from app.api.v1.admin import feedback as admin_feedback
from app.api.v1.admin import llm_configs as admin_llm
from app.api.v1.admin import podcasts as admin_podcasts
from app.api.v1.admin import quota as admin_quota
from app.api.v1.admin import rss_sources as admin_rss
from app.api.v1.admin import tiers as admin_tiers
from app.api.v1.admin import users as admin_users
from app.core.config import settings
from app.middleware.cors_middleware import CustomCORSMiddleware
from app.middleware.rate_limiting import limiter, rate_limit_exceeded_handler
from app.middleware.request_tracing import RequestTracingMiddleware


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Lifespan context manager for application startup and shutdown.
    Replaces deprecated on_event handlers.
    """
    # Startup: Initialize structured logging
    from app.core.logging import configure_logging, get_logger

    # Configure logging based on environment
    environment = settings.ENVIRONMENT.lower()
    if environment not in ("development", "production"):
        environment = "production"  # Default to production for safety

    configure_logging(environment)

    # Log startup event
    logger = get_logger(__name__)
    logger.info(
        "application_started",
        app_name=settings.APP_NAME,
        environment=settings.ENVIRONMENT,
        debug_mode=settings.DEBUG,
    )

    yield  # Application is running

    # Shutdown: Add cleanup logic here if needed in future
    logger.info("application_shutdown", app_name=settings.APP_NAME)


# Create FastAPI application with lifespan handler
app = FastAPI(
    title=settings.APP_NAME,
    description="AI-powered news podcast generation platform",
    version="0.1.0",
    debug=settings.DEBUG,
    lifespan=lifespan,
    redirect_slashes=False,  # Disable automatic redirects to prevent CORS issues
)

# Configure rate limiting (must be added before other middleware)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, cast(Any, rate_limit_exceeded_handler))
if settings.RATE_LIMIT_ENABLED:
    app.add_middleware(SlowAPIMiddleware)

# Configure request tracing middleware (must be added before CORS)
app.add_middleware(RequestTracingMiddleware)

# Configure CORS using custom middleware
# This middleware returns 200 for all OPTIONS requests but only includes
# allow-origin header for authorized origins (more permissive than standard)
app.add_middleware(
    CustomCORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register exception handlers
app.add_exception_handler(IntegrityError, duplicate_email_handler)

# Include routers
app.include_router(auth.router)  # Auth uses /auth prefix (no /api/v1)
app.include_router(users.router, prefix="/api/v1")  # Users uses /api/v1/users prefix
app.include_router(audio.router, prefix="/api/v1")
app.include_router(rss_sources.router)
app.include_router(casters.router)
app.include_router(llm_configs.router, prefix="/api/v1")

# IMPORTANT: public_podcasts must come FIRST to prevent route conflicts
# public_podcasts has static route (/podcasts/public) which must be matched before
# any /{podcast_id} routes from other routers (podcast_wizard and podcasts)
app.include_router(public_podcasts.router)  # Public podcast discovery (no auth required)

# podcast_wizard has static routes (/content-areas, /casters/references) AND /{podcast_id}
# Must come after public_podcasts but before podcasts
app.include_router(podcast_wizard.router, prefix="/api/v1")  # Wizard routes

# podcasts has dynamic route (/{podcast_id}) - must come last
app.include_router(podcasts.router)  # Legacy podcast routes (dynamic /{podcast_id})

app.include_router(podcast_schedules.router)
app.include_router(admin_schedules.router)
app.include_router(articles.router)
app.include_router(episodes.router, prefix="/api/v1")
app.include_router(topics.router)
app.include_router(user_podcasts.router)
app.include_router(user_podcasts.dashboard_router)
# NOTE: user_profile endpoints are now handled by routes/users.py under /api/v1/users/me/*
# Removing duplicate registration to prevent routing conflicts (DD-17)
# app.include_router(user_profile.router)
app.include_router(content_areas.router, prefix="/api/v1")
app.include_router(podcasts_f004.router, prefix="/api/v1/f004")
app.include_router(podcasts_f058.router)  # F058: Enhanced Podcast View API (routes include prefix)
app.include_router(webhooks.router)  # Webhook endpoints for external integrations
app.include_router(billing.router, prefix="/api/v1")  # F047: Billing and subscription endpoints
app.include_router(tiers.router, prefix="/api/v1")  # F048: Tier comparison and user tier info
app.include_router(pricing.router, prefix="/api/v1")  # F051: Dynamic pricing endpoint
app.include_router(quota.router)  # F048: User quota and balance endpoints (router has prefix)
app.include_router(notifications.router, prefix="/api/v1")  # DD-F060: User notifications
app.include_router(schedule_history.router, prefix="/api/v1")  # DD-F060: Schedule run history
app.include_router(feedback.router, prefix="/api/v1")  # F080: User feedback and communication
app.include_router(subscriptions.router, prefix="/api/v1")  # F083: Public library subscriptions
app.include_router(usage.router, prefix="/api/v1")  # F094: Usage history view

# Simple admin routers (for authorization testing)
app.include_router(admin.router)  # Simple admin endpoints at /admin prefix

# Admin interface routers (React-Admin)
app.include_router(admin_dashboard.router, prefix="/api/v1")  # DD-F005 Admin Dashboard
app.include_router(admin_rss.router)
app.include_router(admin_casters.router)
app.include_router(admin_llm.router)
app.include_router(admin_users.router)
app.include_router(admin_podcasts.router)
app.include_router(admin_episodes.router)
app.include_router(launch_processes.router)
app.include_router(admin_analytics.router, prefix="/api/v1")
app.include_router(task_queue.router)
app.include_router(audit_security.router)
app.include_router(admin_tiers.router)  # F048: Admin tier management (routes include prefix)
app.include_router(admin_feedback.router)  # F080: Admin feedback management (routes include prefix)
app.include_router(admin_quota.router)  # F049: Admin quota management (routes include prefix)

# Mount static files for audio playback with CORS support
# This allows frontend to access audio files via HTTP URLs
# Audio files are stored in /output directory and served at /audio path
audio_output_path = Path(settings.LOCAL_STORAGE_PATH)
if audio_output_path.exists():
    from starlette.applications import Starlette
    from starlette.middleware.cors import CORSMiddleware as StarletteCORS

    # Create a sub-app for static files with its own CORS middleware
    static_app = Starlette()
    static_app.add_middleware(
        StarletteCORS,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["GET", "HEAD", "OPTIONS"],
        allow_headers=["*"],
    )
    static_app.mount("/", StaticFiles(directory=str(audio_output_path)), name="static_audio")

    app.mount("/audio", static_app, name="audio")


@app.get("/")
async def root() -> dict[str, str]:
    """Root endpoint - health check."""
    return {"message": "PodForger API is running", "version": "0.1.0"}


@app.get("/health")
async def health_check() -> dict:
    """Health check endpoint for monitoring.

    Returns overall status and individual dependency checks.
    Status is "healthy" when all critical services are up,
    "degraded" when optional services are down, or "unhealthy"
    when critical services are down.
    """
    import time

    import httpx
    from sqlalchemy import text

    from app.core.database import async_session_maker

    checks: dict[str, dict] = {}
    start = time.monotonic()

    # --- Critical services (affect overall status) ---

    # PostgreSQL
    try:
        async with async_session_maker() as session:
            await session.execute(text("SELECT 1"))
        checks["database"] = {"status": "up"}
    except Exception as e:
        checks["database"] = {"status": "down", "error": str(e)}

    # --- Optional services (reported but don't make status "unhealthy") ---

    async with httpx.AsyncClient(timeout=3.0) as client:
        # Ollama (LLM)
        try:
            resp = await client.get(f"{settings.OLLAMA_URL}/api/tags")
            checks["ollama"] = {"status": "up" if resp.status_code == 200 else "down"}
        except Exception as e:
            checks["ollama"] = {"status": "down", "error": str(e)}

        # TTS Service (VibeVoice API)
        try:
            resp = await client.get(f"{settings.AUDIO_API_URL}/health")
            checks["tts"] = {"status": "up" if resp.status_code == 200 else "down"}
        except Exception as e:
            checks["tts"] = {"status": "down", "error": str(e)}

    elapsed_ms = round((time.monotonic() - start) * 1000)

    critical_services = ["database"]
    optional_services = ["ollama", "tts"]

    critical_up = all(checks.get(s, {}).get("status") == "up" for s in critical_services)
    optional_up = all(checks.get(s, {}).get("status") == "up" for s in optional_services)

    if not critical_up:
        status = "unhealthy"
    elif not optional_up:
        status = "degraded"
    else:
        status = "healthy"

    return {
        "status": status,
        "checks": checks,
        "response_time_ms": elapsed_ms,
    }
