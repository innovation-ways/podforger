"""
Webhook endpoints for external service integrations.

This module handles incoming webhooks from external services like Brevo and Stripe.
"""

import hashlib
import hmac
import json
import logging
from datetime import UTC, datetime

import stripe
import structlog
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.permissions import require_admin
from app.core.config import settings
from app.core.database import get_db
from app.models.billing import StripeWebhookEvent
from app.models.user import User
from app.services.brevo_email_service import BrevoEmailService
from app.services.stripe_service import StripeService
from app.services.webhook_service import WebhookService

logger_struct = structlog.get_logger()
logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/webhooks", tags=["webhooks"])

# Initialize Stripe services
stripe_service = StripeService()
webhook_service = WebhookService()


def verify_brevo_signature(payload: bytes, signature: str, secret: str) -> bool:
    """
    Verify Brevo webhook signature using HMAC-SHA256.

    Args:
        payload: Raw request body bytes
        signature: Signature from X-Brevo-Signature header
        secret: Webhook secret from Brevo dashboard

    Returns:
        True if signature is valid or secret is not configured (dev mode)
        False if signature verification fails
    """
    if not secret:
        # Skip verification in development when no secret is configured
        return True

    if not signature:
        return False

    expected = hmac.new(
        secret.encode("utf-8"),
        payload,
        hashlib.sha256,
    ).hexdigest()

    # Use constant-time comparison to prevent timing attacks
    return hmac.compare_digest(signature, expected)


@router.post("/brevo")
async def handle_brevo_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> Response:
    """
    Handle incoming webhook from Brevo email service.

    SECURITY: Verifies webhook signature using HMAC-SHA256 to prevent spoofing.
    In production, BREVO_WEBHOOK_SECRET must be configured.

    Processes email event notifications like:
    - Email delivered
    - Email bounced
    - Email marked as spam
    - Email unsubscribed

    Args:
        request: FastAPI request containing webhook data
        db: Database session

    Returns:
        200 OK response on success
        401 Unauthorized if signature verification fails

    Raises:
        HTTPException: 401 if webhook signature is invalid
    """
    # Get raw body for signature verification (must be done before parsing)
    body = await request.body()

    # Verify webhook signature
    signature = request.headers.get("X-Brevo-Signature", "")
    if not verify_brevo_signature(body, signature, settings.BREVO_WEBHOOK_SECRET):
        logger_struct.warning(
            "brevo_webhook_signature_invalid",
            signature_prefix=signature[:10] + "..." if len(signature) > 10 else signature,
            has_secret=bool(settings.BREVO_WEBHOOK_SECRET),
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid webhook signature",
        )

    try:
        # Parse JSON after signature verification
        webhook_data = json.loads(body)

        logger_struct.info(
            "brevo_webhook_received",
            event_type=webhook_data.get("event"),
            email=webhook_data.get("email"),
        )

        # Process webhook using Brevo service
        email_service = BrevoEmailService()
        await email_service.handle_webhook(webhook_data, db)

        return Response(status_code=200)

    except json.JSONDecodeError as e:
        logger_struct.error(
            "brevo_webhook_json_error",
            error=str(e),
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid JSON payload",
        ) from e

    except Exception as e:
        # Log error but return 200 to prevent webhook retries for processing errors
        logger_struct.error(
            "brevo_webhook_processing_error",
            error=str(e),
            event_type=webhook_data.get("event") if "webhook_data" in locals() else None,
        )
        return Response(status_code=200)


@router.post("/stripe")
async def stripe_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> dict[str, bool]:
    """
    Handle Stripe webhook events.

    CRITICAL SECURITY:
    - Verifies webhook signature to prevent spoofing
    - Checks idempotency to prevent duplicate processing
    - Logs all events for debugging and audit trail

    Supported events:
    - customer.subscription.created
    - customer.subscription.updated
    - customer.subscription.deleted
    - invoice.payment_succeeded
    - invoice.payment_failed
    - customer.subscription.trial_will_end
    - payment_method.attached
    - payment_method.detached

    Returns 200 OK to Stripe to acknowledge receipt.
    """
    # Get raw payload and signature
    payload = await request.body()
    sig_header = request.headers.get("Stripe-Signature")

    if not sig_header:
        logger.error("Missing Stripe-Signature header")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Missing signature header",
        )

    if not settings.STRIPE_WEBHOOK_SECRET:
        logger.error("STRIPE_WEBHOOK_SECRET not configured")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Webhook secret not configured",
        )

    # 1. Verify signature
    try:
        event = stripe_service.verify_webhook_signature(
            payload=payload,
            signature=sig_header,
            secret=settings.STRIPE_WEBHOOK_SECRET,
        )
    except ValueError as e:
        logger.error(f"Invalid webhook payload: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid payload",
        ) from e
    except stripe.error.SignatureVerificationError as e:
        logger.error(f"Invalid webhook signature: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid signature",
        ) from e

    # 2. Check idempotency (prevent duplicate processing)
    existing = await db.execute(
        select(StripeWebhookEvent).where(StripeWebhookEvent.stripe_event_id == event.id)
    )
    if existing.scalar_one_or_none():
        logger.info(f"Event {event.id} already processed")
        return {"received": True}

    # 3. Log event to database
    webhook_event = StripeWebhookEvent(
        stripe_event_id=event.id,
        event_type=event.type,
        api_version=event.api_version,
        payload=event.to_dict(),
        processed=False,
    )
    db.add(webhook_event)
    await db.commit()

    # 4. Process event
    try:
        await webhook_service.handle_event(db=db, event=event)

        webhook_event.processed = True
        webhook_event.processed_at = datetime.now(UTC)

        logger.info(f"Successfully processed webhook event: {event.type} ({event.id})")

    except Exception as e:
        logger.error(f"Error processing webhook event {event.id}: {e}", exc_info=True)

        webhook_event.processing_error = str(e)

        # Re-raise to return 500 to Stripe (triggers retry)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error processing webhook",
        ) from e

    finally:
        await db.commit()

    return {"received": True}


@router.get("/stripe/events")
async def list_webhook_events(
    limit: int = 20,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> dict[str, list[dict[str, str | bool | None]]]:
    """
    List recent webhook events (for debugging and monitoring).

    Requires admin authentication for security.

    Args:
        limit: Maximum number of events to return (default: 20)
        current_user: Current authenticated admin user
        db: Database session

    Returns:
        List of recent webhook events with processing status
    """
    stmt = select(StripeWebhookEvent).order_by(StripeWebhookEvent.received_at.desc()).limit(limit)
    result = await db.execute(stmt)
    events = result.scalars().all()

    return {
        "events": [
            {
                "webhook_event_id": str(event.webhook_event_id),
                "stripe_event_id": event.stripe_event_id,
                "event_type": event.event_type,
                "processed": event.processed,
                "processing_error": event.processing_error,
                "received_at": event.received_at.isoformat(),
                "processed_at": event.processed_at.isoformat() if event.processed_at else None,
            }
            for event in events
        ]
    }
