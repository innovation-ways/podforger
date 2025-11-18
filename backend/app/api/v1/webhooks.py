"""
Webhook endpoints for external service integrations.

This module handles incoming webhooks from external services like Brevo.
"""

import structlog
from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.services.brevo_email_service import BrevoEmailService

logger = structlog.get_logger()

router = APIRouter(prefix="/api/v1/webhooks", tags=["webhooks"])


@router.post("/brevo")
async def handle_brevo_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """
    Handle incoming webhook from Brevo email service.

    Processes email event notifications like:
    - Email delivered
    - Email bounced
    - Email marked as spam
    - Email unsubscribed

    Args:
        request: FastAPI request containing webhook data
        db: Database session

    Returns:
        200 OK response (always, even on errors, to prevent retries)
    """
    try:
        # Parse webhook data
        webhook_data = await request.json()

        logger.info(
            "brevo_webhook_received",
            event_type=webhook_data.get("event"),
            email=webhook_data.get("email"),
        )

        # Process webhook using Brevo service
        email_service = BrevoEmailService()
        await email_service.handle_webhook(webhook_data, db)

        return Response(status_code=200)

    except Exception as e:
        # Log error but return 200 to prevent webhook retries
        logger.error(
            "brevo_webhook_error",
            error=str(e),
            webhook_data=webhook_data if "webhook_data" in locals() else None,
        )
        return Response(status_code=200)
