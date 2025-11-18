"""
Billing API endpoints for F047 Stripe integration.

Provides REST API for:
- Subscription management
- Payment methods
- Invoice queries
- A la carte minute purchases
- Stripe Customer Portal
"""

from typing import Optional
import logging

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
import stripe

from app.core.database import get_db
from app.core.config import settings
from app.api.dependencies import get_current_user
from app.models.user import User
from app.models.billing import SubscriptionPlan
from app.schemas.billing import (
    SubscriptionPlanListResponse,
    SubscriptionPlanResponse,
    SubscriptionResponse,
    SubscriptionCreateRequest,
    SubscriptionCreateResponse,
    SubscriptionCancelRequest,
    SubscriptionCancelResponse,
    SubscriptionReactivateResponse,
    PaymentMethodListResponse,
    PaymentMethodResponse,
    PaymentMethodAddRequest,
    PaymentMethodAddResponse,
    PaymentMethodSetDefaultResponse,
    InvoiceListResponse,
    InvoiceResponse,
    MinutePurchaseRequest,
    MinutePurchaseResponse,
    PortalSessionRequest,
    PortalSessionResponse,
    UsageSummaryResponse,
)
from app.services.stripe_service import StripeService
from app.services.subscription_service import SubscriptionService
from app.services.billing_service import BillingService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/billing", tags=["billing"])

# Initialize services
stripe_service = StripeService()
subscription_service = SubscriptionService()
billing_service = BillingService()


# ===================================================================
# Subscription Plan Endpoints
# ===================================================================

@router.get("/plans", response_model=SubscriptionPlanListResponse)
async def list_plans(
    db: AsyncSession = Depends(get_db),
) -> SubscriptionPlanListResponse:
    """
    List all active subscription plans.

    Public endpoint - no authentication required.
    Returns Free and Pro tier details for display on pricing page.
    """
    plans = await subscription_service.list_active_plans(db)
    return SubscriptionPlanListResponse(
        plans=[SubscriptionPlanResponse.model_validate(plan) for plan in plans]
    )


# ===================================================================
# Subscription Endpoints
# ===================================================================

@router.get("/subscriptions/current", response_model=SubscriptionResponse)
async def get_current_subscription(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SubscriptionResponse:
    """
    Get authenticated user's current subscription.

    Returns subscription details including plan, billing period, and status.
    """
    subscription = await subscription_service.get_user_subscription(
        db=db,
        user_id=current_user.user_id,
    )

    if not subscription:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No active subscription found",
        )

    # Calculate effective price (considering grandfathered pricing)
    effective_price = await subscription_service.apply_grandfathered_pricing(subscription)

    # Build response
    response_data = {
        "subscription_id": subscription.subscription_id,
        "user_id": subscription.user_id,
        "plan": SubscriptionPlanResponse.model_validate(subscription.plan),
        "status": subscription.status,
        "tier": subscription.tier,
        "current_period_start": subscription.current_period_start,
        "current_period_end": subscription.current_period_end,
        "cancel_at_period_end": subscription.cancel_at_period_end,
        "canceled_at": subscription.canceled_at,
        "effective_price_cents": effective_price,
        "stripe_subscription_id": subscription.stripe_subscription_id,
        "created_at": subscription.created_at,
    }

    return SubscriptionResponse(**response_data)


@router.post("/subscriptions/create", response_model=SubscriptionCreateResponse, status_code=status.HTTP_201_CREATED)
async def create_subscription(
    request: SubscriptionCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SubscriptionCreateResponse:
    """
    Create new Pro subscription for user.

    Requires payment method ID from Stripe.js frontend integration.
    Creates Stripe subscription and database record.
    """
    # 1. Validate plan
    plan = await subscription_service.get_plan_by_id(db, request.plan_id)
    if not plan or not plan.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or inactive plan",
        )

    # 2. Check existing subscription
    existing = await subscription_service.get_user_subscription(db, current_user.user_id)
    if existing and existing.tier == "pro":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User already has Pro subscription",
        )

    try:
        # 3. Create/retrieve Stripe customer
        stripe_customer_id = existing.stripe_customer_id if existing else None
        stripe_customer = await stripe_service.get_or_create_customer(
            email=current_user.email,
            name=current_user.full_name or current_user.email,
            user_id=current_user.user_id,
            stripe_customer_id=stripe_customer_id,
        )

        # 4. Create Stripe subscription
        stripe_subscription = await stripe_service.create_subscription(
            customer_id=stripe_customer.id,
            price_id=plan.stripe_price_id,
            payment_method_id=request.payment_method_id,
        )

        # 5. Create/update database record
        if existing:
            # Update existing Free subscription to Pro
            subscription = await subscription_service.update_subscription_from_stripe(
                db=db,
                subscription=existing,
                status=stripe_subscription.status,
                current_period_start=datetime.fromtimestamp(stripe_subscription.current_period_start),
                current_period_end=datetime.fromtimestamp(stripe_subscription.current_period_end),
                cancel_at_period_end=False,
            )
            subscription.plan_id = plan.plan_id
            subscription.tier = plan.name
            subscription.stripe_subscription_id = stripe_subscription.id
        else:
            # Create new subscription
            from datetime import datetime
            subscription = await subscription_service.create_subscription(
                db=db,
                user_id=current_user.user_id,
                plan_id=plan.plan_id,
                stripe_subscription_id=stripe_subscription.id,
                stripe_customer_id=stripe_customer.id,
                status=stripe_subscription.status,
                current_period_start=datetime.fromtimestamp(stripe_subscription.current_period_start),
                current_period_end=datetime.fromtimestamp(stripe_subscription.current_period_end),
            )

        await db.commit()

        return SubscriptionCreateResponse(
            subscription_id=subscription.subscription_id,
            status=subscription.status,
            tier=subscription.tier,
            current_period_start=subscription.current_period_start,
            current_period_end=subscription.current_period_end,
            stripe_subscription_id=subscription.stripe_subscription_id,
        )

    except stripe.error.CardError as e:
        logger.error(f"Card payment error: {e.user_message}")
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail=f"Payment failed: {e.user_message}",
        )
    except stripe.error.StripeError as e:
        logger.error(f"Stripe API error: {e}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Stripe API error",
        )


@router.post("/subscriptions/cancel", response_model=SubscriptionCancelResponse)
async def cancel_subscription(
    request: SubscriptionCancelRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SubscriptionCancelResponse:
    """
    Cancel user's Pro subscription (downgrade at period end).

    User retains Pro access until current billing period ends.
    Subscription automatically downgrades to Free on period end.
    """
    subscription = await subscription_service.get_user_subscription(db, current_user.user_id)

    if not subscription or subscription.tier != "pro":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No active Pro subscription to cancel",
        )

    try:
        # Cancel in Stripe
        await stripe_service.cancel_subscription(
            subscription_id=subscription.stripe_subscription_id,
            at_period_end=True,
        )

        # Update database
        from datetime import datetime
        subscription.cancel_at_period_end = True
        subscription.canceled_at = datetime.utcnow()

        await db.commit()

        return SubscriptionCancelResponse(
            subscription_id=subscription.subscription_id,
            status=subscription.status,
            cancel_at_period_end=True,
            canceled_at=subscription.canceled_at,
            access_until=subscription.current_period_end,
        )

    except stripe.error.StripeError as e:
        logger.error(f"Stripe cancel error: {e}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Stripe API error",
        )


@router.post("/subscriptions/reactivate", response_model=SubscriptionReactivateResponse)
async def reactivate_subscription(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SubscriptionReactivateResponse:
    """
    Reactivate canceled Pro subscription.

    Undoes cancellation before period end, preventing downgrade to Free.
    """
    subscription = await subscription_service.get_user_subscription(db, current_user.user_id)

    if not subscription or not subscription.cancel_at_period_end:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No canceled subscription to reactivate",
        )

    try:
        # Reactivate in Stripe
        await stripe_service.reactivate_subscription(
            subscription_id=subscription.stripe_subscription_id,
        )

        # Update database
        subscription.cancel_at_period_end = False
        subscription.canceled_at = None

        await db.commit()

        return SubscriptionReactivateResponse(
            subscription_id=subscription.subscription_id,
            status=subscription.status,
            cancel_at_period_end=False,
            current_period_end=subscription.current_period_end,
        )

    except stripe.error.StripeError as e:
        logger.error(f"Stripe reactivate error: {e}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Stripe API error",
        )


# ===================================================================
# Payment Method Endpoints
# ===================================================================

@router.get("/payment-methods", response_model=PaymentMethodListResponse)
async def list_payment_methods(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PaymentMethodListResponse:
    """
    List user's saved payment methods.
    """
    payment_methods = await billing_service.list_user_payment_methods(db, current_user.user_id)
    return PaymentMethodListResponse(
        payment_methods=[PaymentMethodResponse.model_validate(pm) for pm in payment_methods]
    )


@router.post("/payment-methods", response_model=PaymentMethodAddResponse, status_code=status.HTTP_201_CREATED)
async def add_payment_method(
    request: PaymentMethodAddRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PaymentMethodAddResponse:
    """
    Add new payment method to user's account.
    """
    subscription = await subscription_service.get_user_subscription(db, current_user.user_id)
    if not subscription:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No subscription found",
        )

    try:
        # Attach to Stripe customer
        stripe_pm = await stripe_service.attach_payment_method(
            payment_method_id=request.stripe_payment_method_id,
            customer_id=subscription.stripe_customer_id,
        )

        # Create database record
        card_data = stripe_pm.card if hasattr(stripe_pm, 'card') else None
        payment_method = await billing_service.create_payment_method_record(
            db=db,
            user_id=current_user.user_id,
            subscription_id=subscription.subscription_id,
            stripe_payment_method_id=stripe_pm.id,
            payment_type=stripe_pm.type,
            card_brand=card_data.brand if card_data else None,
            card_last4=card_data.last4 if card_data else None,
            card_exp_month=card_data.exp_month if card_data else None,
            card_exp_year=card_data.exp_year if card_data else None,
        )

        await db.commit()

        return PaymentMethodAddResponse(
            payment_method_id=payment_method.payment_method_id,
            stripe_payment_method_id=payment_method.stripe_payment_method_id,
            card_brand=payment_method.card_brand,
            card_last4=payment_method.card_last4,
        )

    except stripe.error.StripeError as e:
        logger.error(f"Stripe payment method error: {e}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Stripe API error",
        )


@router.delete("/payment-methods/{payment_method_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_payment_method(
    payment_method_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Remove payment method from user's account.
    """
    from uuid import UUID
    try:
        pm_uuid = UUID(payment_method_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid payment method ID format",
        )

    payment_method = await billing_service.get_payment_method_by_id(db, pm_uuid)
    if not payment_method or payment_method.user_id != current_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payment method not found",
        )

    try:
        # Detach from Stripe
        await stripe_service.detach_payment_method(payment_method.stripe_payment_method_id)

        # Delete from database
        await billing_service.delete_payment_method(db, pm_uuid, current_user.user_id)

        await db.commit()

    except stripe.error.StripeError as e:
        logger.error(f"Stripe detach error: {e}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Stripe API error",
        )


@router.post("/payment-methods/{payment_method_id}/default", response_model=PaymentMethodSetDefaultResponse)
async def set_default_payment_method(
    payment_method_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PaymentMethodSetDefaultResponse:
    """
    Set payment method as default.
    """
    from uuid import UUID
    try:
        pm_uuid = UUID(payment_method_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid payment method ID format",
        )

    payment_method = await billing_service.get_payment_method_by_id(db, pm_uuid)
    if not payment_method or payment_method.user_id != current_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payment method not found",
        )

    subscription = await subscription_service.get_user_subscription(db, current_user.user_id)
    if not subscription:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No subscription found",
        )

    try:
        # Set default in Stripe
        await stripe_service.set_default_payment_method(
            customer_id=subscription.stripe_customer_id,
            payment_method_id=payment_method.stripe_payment_method_id,
        )

        # Set default in database
        payment_method = await billing_service.set_default_payment_method(
            db=db,
            user_id=current_user.user_id,
            payment_method_id=pm_uuid,
        )

        await db.commit()

        return PaymentMethodSetDefaultResponse(
            payment_method_id=payment_method.payment_method_id,
            is_default=True,
        )

    except stripe.error.StripeError as e:
        logger.error(f"Stripe set default error: {e}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Stripe API error",
        )


# ===================================================================
# Invoice Endpoints
# ===================================================================

@router.get("/invoices", response_model=InvoiceListResponse)
async def list_invoices(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    status: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> InvoiceListResponse:
    """
    List user's invoices with pagination.

    Supports filtering by status: paid, open, void, uncollectible.
    """
    invoices, total = await billing_service.list_user_invoices(
        db=db,
        user_id=current_user.user_id,
        status=status,
        limit=limit,
        offset=offset,
    )

    return InvoiceListResponse(
        invoices=[InvoiceResponse.model_validate(inv) for inv in invoices],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/invoices/{invoice_id}", response_model=InvoiceResponse)
async def get_invoice(
    invoice_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> InvoiceResponse:
    """
    Get invoice details.
    """
    from uuid import UUID
    try:
        inv_uuid = UUID(invoice_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid invoice ID format",
        )

    invoice = await billing_service.get_invoice_by_id(db, inv_uuid)
    if not invoice or invoice.user_id != current_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invoice not found",
        )

    return InvoiceResponse.model_validate(invoice)


# ===================================================================
# A La Carte Minutes Endpoint
# ===================================================================

@router.post("/minutes/purchase", response_model=MinutePurchaseResponse, status_code=status.HTTP_201_CREATED)
async def purchase_minutes(
    request: MinutePurchaseRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MinutePurchaseResponse:
    """
    Purchase a la carte minutes.

    Minimum 10 minutes at $0.50/minute.
    Minutes expire after 12 months.
    """
    # Calculate price
    amount_cents = request.minutes * 50  # $0.50 per minute

    subscription = await subscription_service.get_user_subscription(db, current_user.user_id)
    if not subscription:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No subscription found",
        )

    try:
        # Create and pay invoice in Stripe
        stripe_invoice = await stripe_service.create_invoice_item_and_pay(
            customer_id=subscription.stripe_customer_id,
            description=f"{request.minutes} minutes",
            amount_cents=amount_cents,
            payment_method_id=request.payment_method_id,
        )

        # Create usage record and invoice in database
        usage_record, invoice = await billing_service.purchase_minutes(
            db=db,
            user_id=current_user.user_id,
            minutes=request.minutes,
            amount_cents=amount_cents,
            stripe_invoice_id=stripe_invoice.id,
        )

        await db.commit()

        return MinutePurchaseResponse(
            usage_record_id=usage_record.usage_record_id,
            minutes=usage_record.minutes,
            amount_cents=amount_cents,
            expires_at=usage_record.expires_at,
            invoice_id=invoice.invoice_id,
            stripe_invoice_id=stripe_invoice.id,
        )

    except stripe.error.CardError as e:
        logger.error(f"Card payment error: {e.user_message}")
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail=f"Payment failed: {e.user_message}",
        )
    except stripe.error.StripeError as e:
        logger.error(f"Stripe API error: {e}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Stripe API error",
        )


# ===================================================================
# Customer Portal Endpoint
# ===================================================================

@router.post("/portal-session", response_model=PortalSessionResponse)
async def create_portal_session(
    request: PortalSessionRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PortalSessionResponse:
    """
    Create Stripe Customer Portal session.

    Returns URL to redirect user to Stripe-hosted billing portal.
    User can update payment methods, view invoices, and manage billing address.
    """
    subscription = await subscription_service.get_user_subscription(db, current_user.user_id)
    if not subscription:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No subscription found",
        )

    try:
        session = await stripe_service.create_portal_session(
            customer_id=subscription.stripe_customer_id,
            return_url=request.return_url,
        )

        return PortalSessionResponse(url=session.url)

    except stripe.error.StripeError as e:
        logger.error(f"Stripe portal session error: {e}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Stripe API error",
        )
