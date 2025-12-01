"""
Pricing API endpoints for F051 - Dynamic Pricing System.

Provides public endpoint for combined tier configuration and pricing data.
"""


from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_optional_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.pricing import PricingResponse
from app.services.pricing_service import pricing_service

router = APIRouter(prefix="/pricing", tags=["Pricing"])


@router.get(
    "",
    response_model=PricingResponse,
    summary="Get pricing information",
    description="""
    Returns combined tier configuration and pricing data.
    Public endpoint - authentication optional for user context.

    **Response includes:**
    - All active tiers with quotas and features
    - Subscription pricing from database
    - Current user's tier (if authenticated)

    **Caching:**
    - Server-side: 5 minute TTL
    - Client recommendation: 1 hour staleTime
    """,
    responses={
        200: {
            "description": "Pricing data",
            "model": PricingResponse,
        },
        500: {
            "description": "Internal server error",
        },
    },
)
async def get_pricing(
    db: AsyncSession = Depends(get_db),
    current_user: User | None = Depends(get_optional_current_user)
) -> PricingResponse:
    """
    Get pricing information for all tiers.

    Public endpoint - authentication optional for user context.
    Returns all active tiers with their quotas, features, and pricing.
    """
    user_tier = None
    if current_user:
        # Get user's current tier from their subscription or default to 'free'
        # Note: subscription relationship may not be loaded, so we check safely
        if (
            hasattr(current_user, 'subscription')
            and current_user.subscription is not None
            and hasattr(current_user.subscription, 'tier')
        ):
            user_tier = current_user.subscription.tier
        else:
            user_tier = "free"

    return await pricing_service.get_pricing(db, user_tier)
