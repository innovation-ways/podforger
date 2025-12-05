"""
Admin tier management endpoints.

Admin-only endpoints:
- POST /api/v1/admin/users/{user_id}/grant-pro - Grant free Pro access
- POST /api/v1/admin/users/{user_id}/extend-subscription - Extend subscription
"""

from datetime import datetime, timedelta

# UUID import removed - using integer IDs now
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.permissions import require_admin
from app.core.database import get_db
from app.models.billing import Subscription, SubscriptionPlan
from app.models.user import User
from app.schemas.admin import (
    ExtendSubscriptionRequest,
    ExtendSubscriptionResponse,
    GrantProRequest,
    GrantProResponse,
)

router = APIRouter(tags=["admin-tiers"], prefix="/api/v1/admin")


@router.post("/users/{user_id}/grant-pro", response_model=GrantProResponse)
async def grant_pro_access(
    user_id: int,
    request: GrantProRequest,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Grant free Pro access to a user for a limited time.

    **Admin-only endpoint** - Requires admin privileges.

    Use cases:
    - Promotional access for influencers
    - Compensation for service issues
    - Beta tester rewards
    - Customer success trials

    Request Body:
    - duration_months: Duration in months (1-12)
    - reason: Reason for granting access (for audit trail)

    Example Request:
    ```json
    {
        "duration_months": 3,
        "reason": "Beta tester reward for early adopter"
    }
    ```

    Example Response:
    ```json
    {
        "subscription_id": 123,
        "user_id": 456,
        "tier": "pro",
        "granted_until": "2026-02-18T00:00:00Z",
        "reason": "Beta tester reward"
    }
    ```
    """
    # Verify user exists
    stmt = select(User).where(User.id == user_id)
    result = await db.execute(stmt)
    target_user = result.scalar_one_or_none()

    if not target_user:
        raise HTTPException(
            status_code=404,
            detail=f"User {user_id} not found"
        )

    # Get or create Pro plan
    stmt = select(SubscriptionPlan).where(SubscriptionPlan.name == "pro")
    result = await db.execute(stmt)
    pro_plan = result.scalar_one_or_none()

    if not pro_plan:
        raise HTTPException(
            status_code=500,
            detail="Pro plan not found in database"
        )

    # Check if user already has subscription
    stmt = select(Subscription).where(Subscription.user_id == target_user.id)
    result = await db.execute(stmt)
    existing_subscription = result.scalar_one_or_none()

    now = datetime.utcnow()
    granted_until = now + timedelta(days=request.duration_months * 30)

    if existing_subscription:
        # Update existing subscription
        existing_subscription.tier = "pro"
        existing_subscription.status = "active"
        existing_subscription.current_period_start = now
        existing_subscription.current_period_end = granted_until
        existing_subscription.cancel_at_period_end = False
        existing_subscription.canceled_at = None

        subscription_id = existing_subscription.subscription_id
    else:
        # Create new subscription (free Pro access, no Stripe ID)
        new_subscription = Subscription(
            user_id=target_user.id,
            plan_id=pro_plan.plan_id,
            stripe_subscription_id=None,  # No Stripe - free access
            stripe_customer_id=f"manual_{target_user.id}",  # Manual customer ID
            tier="pro",
            status="active",
            current_period_start=now,
            current_period_end=granted_until,
            cancel_at_period_end=False
        )
        db.add(new_subscription)
        await db.flush()  # Flush to get the auto-generated subscription_id
        subscription_id = new_subscription.subscription_id

    await db.commit()

    # Log audit event (future enhancement)
    # await audit_service.log_event(
    #     action="grant_pro_access",
    #     admin_user_id=current_user.id,
    #     target_user_id=user_id,
    #     details={"duration_months": request.duration_months, "reason": request.reason}
    # )

    return GrantProResponse(
        subscription_id=subscription_id,
        user_id=target_user.id,
        tier="pro",
        granted_until=granted_until,
        reason=request.reason
    )


@router.post("/users/{user_id}/extend-subscription", response_model=ExtendSubscriptionResponse)
async def extend_subscription(
    user_id: int,
    request: ExtendSubscriptionRequest,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Extend existing subscription period.

    **Admin-only endpoint** - Requires admin privileges.

    Use cases:
    - Compensation for service outages
    - Goodwill gesture for support issues
    - Extend trial period

    Request Body:
    - extend_months: Months to extend (1-12)

    Example Request:
    ```json
    {
        "extend_months": 1
    }
    ```

    Example Response:
    ```json
    {
        "subscription_id": 123,
        "new_period_end": "2026-01-18T00:00:00Z",
        "extended_months": 1
    }
    ```
    """
    # Get user's subscription
    stmt = (
        select(Subscription)
        .where(
            Subscription.user_id == user_id,
            Subscription.status == "active"
        )
    )
    result = await db.execute(stmt)
    subscription = result.scalar_one_or_none()

    if not subscription:
        raise HTTPException(
            status_code=404,
            detail=f"No active subscription found for user {user_id}"
        )

    # Extend subscription period
    extension_days = request.extend_months * 30
    subscription.current_period_end = subscription.current_period_end + timedelta(days=extension_days)

    await db.commit()

    # Log audit event (future enhancement)
    # await audit_service.log_event(
    #     action="extend_subscription",
    #     admin_user_id=current_user.id,
    #     target_user_id=user_id,
    #     details={"extend_months": request.extend_months}
    # )

    return ExtendSubscriptionResponse(
        subscription_id=subscription.subscription_id,
        new_period_end=subscription.current_period_end,
        extended_months=request.extend_months
    )
