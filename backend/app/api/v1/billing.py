"""
Billing API endpoints for F047 Stripe integration.

Provides REST API for:
- Subscription management
- Payment methods
- Invoice queries
- A la carte minute purchases
- Stripe Customer Portal
"""

import logging
from datetime import UTC, datetime

import stripe
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.billing import (
    InvoiceListResponse,
    InvoiceResponse,
    # F084: Minute Package schemas
    MinutePackageListResponse,
    MinutePackageResponse,
    MinutePurchaseRequest,
    MinutePurchaseResponse,
    PackageCheckoutRequest,
    PackageCheckoutResponse,
    PaymentMethodAddRequest,
    PaymentMethodAddResponse,
    PaymentMethodListResponse,
    PaymentMethodResponse,
    PaymentMethodSetDefaultResponse,
    PortalSessionRequest,
    PortalSessionResponse,
    SubscriptionCancelRequest,
    SubscriptionCancelResponse,
    # F089: Subscription Checkout schemas
    SubscriptionCheckoutRequest,
    SubscriptionCheckoutResponse,
    SubscriptionCreateRequest,
    SubscriptionCreateResponse,
    SubscriptionPlanListResponse,
    SubscriptionPlanResponse,
    SubscriptionReactivateResponse,
    SubscriptionResponse,
    SwitchIntervalRequest,
    SwitchIntervalResponse,
)
from app.services.billing_service import BillingService
from app.services.minute_package_service import MinutePackageService
from app.services.stripe_service import StripeService
from app.services.subscription_service import SubscriptionService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/billing", tags=["billing"])

# Initialize services
stripe_service = StripeService()
subscription_service = SubscriptionService()
billing_service = BillingService()
minute_package_service = MinutePackageService()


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
# Minute Package Endpoints (F084)
# ===================================================================


@router.get("/packages", response_model=MinutePackageListResponse)
async def list_packages(
    db: AsyncSession = Depends(get_db),
) -> MinutePackageListResponse:
    """
    List all active minute packages.

    Public endpoint - no authentication required.
    Returns available minute packages for a la carte purchase.

    Response includes:
    - package_id: Unique identifier
    - name: Internal name
    - display_name: User-facing name
    - minutes: Number of minutes included
    - price_cents: Price in cents
    - price_display: Formatted price string
    - savings_percent: Optional savings badge
    - is_popular: Whether to show "Most Popular" badge
    """
    packages = await minute_package_service.list_active_packages(db)
    return MinutePackageListResponse(
        packages=[MinutePackageResponse.model_validate(pkg) for pkg in packages]
    )


@router.post(
    "/packages/{package_id}/checkout",
    response_model=PackageCheckoutResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_package_checkout(
    package_id: int,
    request: PackageCheckoutRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PackageCheckoutResponse:
    """
    Create Stripe Checkout session for package purchase.

    Requires authentication. Redirects user to Stripe-hosted checkout.

    Args:
        package_id: ID of the package to purchase
        request: Contains success_url and cancel_url for redirects

    Returns:
        checkout_url: URL to redirect user to Stripe Checkout
        session_id: Session ID for webhook correlation
    """
    # 1. Get and validate package
    package = await minute_package_service.get_package_by_id(db, package_id)
    if not package or not package.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Package not found or not available",
        )

    # 2. Get or create Stripe customer
    subscription = await subscription_service.get_user_subscription(db, current_user.user_id)
    stripe_customer_id = subscription.stripe_customer_id if subscription else None

    try:
        stripe_customer = await stripe_service.get_or_create_customer(
            email=current_user.email,
            name=current_user.full_name or current_user.email,
            user_id=current_user.user_id,
            stripe_customer_id=stripe_customer_id,
        )

        # 3. Create Stripe Checkout session
        checkout_session = await stripe_service.create_checkout_session(
            customer_id=stripe_customer.id,
            line_items=[
                {
                    "price_data": {
                        "currency": package.currency,
                        "unit_amount": package.price_cents,
                        "product_data": {
                            "name": f"{package.display_name} Package",
                            "description": f"{package.minutes} minutes of audio generation",
                        },
                    },
                    "quantity": 1,
                }
            ],
            mode="payment",
            success_url=request.success_url,
            cancel_url=request.cancel_url,
            metadata={
                "user_id": str(current_user.user_id),
                "package_id": str(package.package_id),
                "minutes": str(package.minutes),
                "purchase_type": "minute_package",
            },
        )

        return PackageCheckoutResponse(
            checkout_url=checkout_session.url,
            session_id=checkout_session.id,
        )

    except stripe.error.StripeError as e:
        logger.error(f"Stripe checkout error: {e}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to create checkout session",
        ) from e


# ===================================================================
# F089: Subscription Checkout Endpoint
# ===================================================================


@router.post(
    "/subscriptions/checkout",
    response_model=SubscriptionCheckoutResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create subscription checkout session",
    description="Creates a Stripe Checkout session for subscription upgrade (F089)",
)
async def create_subscription_checkout(
    request: SubscriptionCheckoutRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SubscriptionCheckoutResponse:
    """
    Create Stripe Checkout session for subscription upgrade.

    F089: Uses Stripe Checkout (not Elements) for subscription purchases.
    Consistent with minute package checkout flow (F084).

    Args:
        request: Checkout request with plan_id, billing_interval, URLs

    Returns:
        SubscriptionCheckoutResponse with checkout_url and session_id

    Raises:
        HTTPException 400: Invalid plan_id or plan not configured
        HTTPException 409: Already subscribed to this tier
    """
    # Get the plan
    plan = await subscription_service.get_plan_by_id(db, request.plan_id)
    if not plan:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid plan ID",
        )

    # Verify plan has Stripe price ID configured
    if not plan.stripe_price_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Plan not configured for checkout",
        )

    # Get user's current subscription
    subscription = await subscription_service.get_user_subscription(db, current_user.user_id)

    # F089-FIX: Check subscription is active AND not expired before using its tier
    # An expired subscription should not block re-subscription to the same tier
    now = datetime.now(UTC)
    if subscription and subscription.status == "active" and subscription.current_period_end > now:
        user_tier = subscription.tier
    else:
        user_tier = "free"

    # Check if already on this tier (normalize names by removing _monthly/_annual suffixes)
    tier_name = plan.name.replace("_monthly", "").replace("_annual", "").lower()
    if user_tier.lower() == tier_name:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Already subscribed to {tier_name} tier",
        )

    try:
        # Get or create Stripe customer
        stripe_customer_id = subscription.stripe_customer_id if subscription else None
        stripe_customer = await stripe_service.get_or_create_customer(
            email=current_user.email,
            name=current_user.full_name or current_user.email,
            user_id=current_user.user_id,
            stripe_customer_id=stripe_customer_id,
        )

        # Create checkout session
        checkout_session = await stripe_service.create_checkout_session(
            customer_id=stripe_customer.id,
            line_items=[
                {
                    "price": plan.stripe_price_id,
                    "quantity": 1,
                }
            ],
            mode="subscription",
            success_url=request.success_url,
            cancel_url=request.cancel_url,
            metadata={
                "user_id": str(current_user.user_id),
                "plan_id": str(plan.plan_id),
                "feature": "F089",
            },
        )

        return SubscriptionCheckoutResponse(
            checkout_url=checkout_session.url,
            session_id=checkout_session.id,
        )

    except stripe.error.StripeError as e:
        logger.error(f"Stripe checkout error: {e}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to create checkout session",
        ) from e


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


@router.post(
    "/subscriptions/create",
    response_model=SubscriptionCreateResponse,
    status_code=status.HTTP_201_CREATED,
)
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
                current_period_start=datetime.fromtimestamp(
                    stripe_subscription.current_period_start, tz=UTC
                ),
                current_period_end=datetime.fromtimestamp(
                    stripe_subscription.current_period_end, tz=UTC
                ),
                cancel_at_period_end=False,
            )
            subscription.plan_id = plan.plan_id
            subscription.tier = plan.name
            subscription.stripe_subscription_id = stripe_subscription.id
        else:
            # Create new subscription
            subscription = await subscription_service.create_subscription(
                db=db,
                user_id=current_user.user_id,
                plan_id=plan.plan_id,
                stripe_subscription_id=stripe_subscription.id,
                stripe_customer_id=stripe_customer.id,
                status=stripe_subscription.status,
                current_period_start=datetime.fromtimestamp(
                    stripe_subscription.current_period_start, tz=UTC
                ),
                current_period_end=datetime.fromtimestamp(
                    stripe_subscription.current_period_end, tz=UTC
                ),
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
        ) from e
    except stripe.error.StripeError as e:
        logger.error(f"Stripe API error: {e}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Stripe API error",
        ) from e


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
        subscription.cancel_at_period_end = True
        subscription.canceled_at = datetime.now(UTC)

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
        ) from e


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
        ) from e


@router.post("/subscriptions/switch-interval", response_model=SwitchIntervalResponse)
async def switch_billing_interval(
    request: SwitchIntervalRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SwitchIntervalResponse:
    """
    Switch between monthly and annual billing (F082).

    **IMPORTANT:** This endpoint initiates the switch via Stripe API.
    The database is NOT updated directly. Updates happen via webhook
    after Stripe confirms the payment/schedule change.

    **Business Rules:**
    - Monthly → Annual: Immediate Stripe modification with proration
      - Payment charged automatically if payment method on file
      - Database updated via `customer.subscription.updated` webhook
    - Annual → Monthly: Scheduled via Stripe for period end
      - No immediate payment
      - Database updated via webhook when schedule applies

    **Request Body:**
    - target_interval: "month" or "year"

    **Response:**
    - success: Whether switch was initiated with Stripe
    - message: Human-readable status
    - stripe_status: Stripe subscription status
    - payment_status: Payment/invoice status (for immediate switches)
    - invoice_id: Stripe invoice ID if created
    - amount_due_cents: Amount due for upgrade
    - effective_date: When change takes effect (for scheduled switches)
    - schedule_id: Stripe schedule ID (for scheduled switches)
    - new_price_cents: New plan price
    - new_interval: "month" or "year"
    - database_updated: False (waiting for webhook)
    - webhook_pending: True (webhook will complete update)

    **Errors:**
    - 400: Invalid request (already on target interval, free tier, etc.)
    - 402: Payment failed (CardError)
    - 502: Stripe API error
    """
    try:
        result = await subscription_service.switch_billing_interval(
            db=db,
            user_id=current_user.user_id,
            target_interval=request.target_interval,
        )

        # NOTE: We do NOT commit here. The database is NOT updated by this endpoint.
        # The webhook handler will update the database when Stripe confirms.

        return SwitchIntervalResponse(**result)

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        ) from e
    except stripe.error.CardError as e:
        # Payment failed - card declined, insufficient funds, etc.
        logger.error(f"Card payment error during interval switch: {e.user_message}")
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail=f"Payment failed: {e.user_message}",
        ) from e
    except stripe.error.StripeError as e:
        logger.error(f"Stripe switch interval error: {e}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Stripe API error. Please try again.",
        ) from e


# ===================================================================
# Payment Method Endpoints (Subscription Management)
# Note: For general payment management, prefer Customer Portal (/portal-session)
# These endpoints are primarily used during subscription creation flow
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


@router.post(
    "/payment-methods", response_model=PaymentMethodAddResponse, status_code=status.HTTP_201_CREATED
)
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
        card_data = stripe_pm.card if hasattr(stripe_pm, "card") else None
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
        ) from e


@router.delete("/payment-methods/{payment_method_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_payment_method(
    payment_method_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    """
    Remove payment method from user's account.
    """
    payment_method = await billing_service.get_payment_method_by_id(db, payment_method_id)
    if not payment_method or payment_method.user_id != current_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payment method not found",
        )

    try:
        # Detach from Stripe
        await stripe_service.detach_payment_method(payment_method.stripe_payment_method_id)

        # Delete from database
        await billing_service.delete_payment_method(db, payment_method_id, current_user.user_id)

        await db.commit()

    except stripe.error.StripeError as e:
        logger.error(f"Stripe detach error: {e}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Stripe API error",
        ) from e


@router.post(
    "/payment-methods/{payment_method_id}/default", response_model=PaymentMethodSetDefaultResponse
)
async def set_default_payment_method(
    payment_method_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PaymentMethodSetDefaultResponse:
    """
    Set payment method as default.
    """
    payment_method = await billing_service.get_payment_method_by_id(db, payment_method_id)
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
            payment_method_id=payment_method_id,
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
        ) from e


# ===================================================================
# Invoice Endpoints
# ===================================================================


@router.get("/invoices", response_model=InvoiceListResponse)
async def list_invoices(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    status: str | None = Query(None),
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
    invoice_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> InvoiceResponse:
    """
    Get invoice details.
    """
    invoice = await billing_service.get_invoice_by_id(db, invoice_id)
    if not invoice or invoice.user_id != current_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invoice not found",
        )

    return InvoiceResponse.model_validate(invoice)


# ===================================================================
# A La Carte Minutes Endpoint (DEPRECATED - use /packages/{id}/checkout)
# ===================================================================


@router.post(
    "/minutes/purchase",
    response_model=MinutePurchaseResponse,
    status_code=status.HTTP_201_CREATED,
    deprecated=True,
    description="DEPRECATED: Use /billing/packages/{package_id}/checkout instead (F084).",
)
async def purchase_minutes(
    request: MinutePurchaseRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MinutePurchaseResponse:
    """
    Purchase a la carte minutes.

    **DEPRECATED**: This endpoint is deprecated and will be removed in a future version.
    Use `/billing/packages/{package_id}/checkout` instead for minute purchases via
    Stripe Checkout (F084).

    Minimum 10 minutes at $0.50/minute.
    Minutes expire after 12 months.
    """
    import warnings

    warnings.warn(
        "POST /billing/minutes/purchase is deprecated. "
        "Use POST /billing/packages/{package_id}/checkout instead.",
        DeprecationWarning,
        stacklevel=2,
    )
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
        ) from e
    except stripe.error.StripeError as e:
        logger.error(f"Stripe API error: {e}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Stripe API error",
        ) from e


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
        ) from e
