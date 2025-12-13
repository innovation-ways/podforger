"""
Health and readiness check endpoints factory.

Provides a factory function to create health check routers
for TTS services with customizable status checks.
"""

from typing import Any, Callable

from fastapi import APIRouter, HTTPException


def create_health_router(
    service_name: str,
    check_ready: Callable[[], bool],
    get_status: Callable[[], dict[str, Any]],
) -> APIRouter:
    """
    Create health check router for a TTS service.

    Creates an APIRouter with /health and /ready endpoints configured
    for the specific service.

    Args:
        service_name: Name of the service (e.g., 'vibevoice-tts')
        check_ready: Function that returns True if service is ready
        get_status: Function that returns dict with service status details

    Returns:
        Configured APIRouter with health endpoints

    Example:
        ```python
        from fastapi import FastAPI
        from tts_common.api.health import create_health_router

        app = FastAPI()

        def is_ready() -> bool:
            return model is not None and len(voice_cache) > 0

        def get_status() -> dict:
            return {
                "model_loaded": model is not None,
                "voices_cached": len(voice_cache),
            }

        router = create_health_router(
            service_name="vibevoice-tts",
            check_ready=is_ready,
            get_status=get_status,
        )
        app.include_router(router, prefix="/api")
        ```
    """
    router = APIRouter(tags=["health"])

    @router.get("/health")
    async def health_check() -> dict[str, Any]:
        """
        Health check endpoint.

        Returns service status including custom status details
        from the get_status callback.

        Returns:
            Health status with service info
        """
        status = get_status()
        return {
            "status": "healthy",
            "service": service_name,
            **status,
        }

    @router.get("/ready")
    async def readiness_check() -> dict[str, Any]:
        """
        Readiness check endpoint.

        Returns 200 if service is ready to process requests,
        503 if not ready.

        Returns:
            Ready status

        Raises:
            HTTPException: 503 if service not ready
        """
        if not check_ready():
            raise HTTPException(
                status_code=503,
                detail="Service not ready",
            )

        return {
            "status": "ready",
            "service": service_name,
        }

    return router
