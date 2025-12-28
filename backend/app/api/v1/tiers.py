"""
Tier API endpoints for tier comparison and user tier information.

Public endpoints:
- GET /api/v1/tiers - Tier comparison for pricing page (public)
- GET /api/v1/users/me/tier - User's tier and quota info (authenticated)
- GET /api/v1/users/me/downgrade-preview - Preview downgrade impact (authenticated)
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.tier import (
    AffectedPodcast,
    AlacarteBreakdown,
    AlacartePackage,
    BillingPeriod,
    DowngradePreviewResponse,
    MonthlyMinutesQuota,
    PodcastQuota,
    TierComparisonResponse,
    TierFeatures,
    UserTierResponse,
)
from app.services.downgrade_service import DowngradeService
from app.services.quota_service import QuotaService
from app.services.subscription_service import SubscriptionService
from app.services.tier_service import TierService
from app.services.usage_service import UsageService

router = APIRouter(tags=["tiers"])


@router.get("/tiers", response_model=TierComparisonResponse)
async def get_tier_comparison(db: AsyncSession = Depends(get_db)) -> TierComparisonResponse:
    """
    Get tier comparison for pricing page.

    **Public endpoint** - No authentication required.

    Returns feature comparison matrix for all active tiers.

    Example Response:
    ```json
    {
        "tiers": [
            {
                "tier_name": "free",
                "display_name": "Free Tier",
                "monthly_minutes_quota": 30,
                "max_podcasts": 3,
                "features": {
                    "can_publish_publicly": false,
                    "has_analytics": false
                }
            },
            {
                "tier_name": "pro",
                "display_name": "Pro Tier",
                "monthly_minutes_quota": 240,
                "max_podcasts": null,
                "features": {
                    "can_publish_publicly": true,
                    "has_analytics": true
                }
            }
        ]
    }
    ```
    """
    tier_service = TierService(db)
    comparison = await tier_service.get_tier_comparison()
    return TierComparisonResponse.model_validate(comparison)


@router.get("/users/me/tier", response_model=UserTierResponse)
async def get_my_tier(
    current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
) -> UserTierResponse:
    """
    Get current user's tier and quota information.

    **Authenticated endpoint** - Requires valid JWT token.

    Returns:
    - Current tier name
    - Podcast quota (current/max)
    - Monthly minutes quota (used/remaining)
    - A la carte minutes balance
    - Billing period
    - Feature flags

    Example Response:
    ```json
    {
        "tier": "free",
        "tier_display_name": "Free Tier",
        "podcasts": {
            "current": 2,
            "max": 3
        },
        "monthly_minutes": {
            "used": 15,
            "quota": 30,
            "remaining": 15,
            "percentage_used": 50.0
        },
        "alacarte_minutes": 0,
        "billing_period": {
            "start": "2025-11-01T00:00:00Z",
            "end": "2025-12-01T00:00:00Z"
        },
        "features": {
            "can_publish_publicly": false,
            "has_analytics": false,
            "has_youtube_integration": false,
            "has_rss_feeds": false
        }
    }
    ```
    """
    tier_service = TierService(db)
    quota_service = QuotaService(db, tier_service)
    subscription_service = SubscriptionService()
    usage_service = UsageService(db, tier_service)

    # Get tier configuration
    tier_name = await tier_service.get_user_tier(current_user.id)
    tier_config = await tier_service.get_user_tier_config(current_user.id)

    # Get quota summary
    quota_summary = await quota_service.get_quota_summary(current_user.id)

    # F091: Get detailed a la carte breakdown
    alacarte_data = await usage_service.get_alacarte_breakdown(current_user.id)
    alacarte_breakdown = None
    if alacarte_data["packages"]:
        alacarte_breakdown = AlacarteBreakdown(
            total_purchased=alacarte_data["total_purchased"],
            total_remaining=alacarte_data["total_remaining"],
            packages=[
                AlacartePackage(
                    usage_record_id=pkg["usage_record_id"],
                    original_minutes=pkg["original_minutes"],
                    remaining_minutes=pkg["remaining_minutes"],
                    expires_at=pkg["expires_at"],
                    days_until_expiry=pkg["days_until_expiry"],
                    description=pkg["description"],
                    purchased_at=pkg["purchased_at"],
                )
                for pkg in alacarte_data["packages"]
            ],
        )

    # F082: Get billing interval from subscription
    billing_interval = "month"  # Default for free tier
    subscription = await subscription_service.get_user_subscription(db, current_user.id)
    if subscription:
        # Query plan directly to avoid SQLAlchemy caching issues
        plan = await subscription_service.get_plan_by_id(db, subscription.plan_id)
        if plan:
            billing_interval = plan.billing_interval or "month"

    return UserTierResponse(
        tier=tier_name,
        tier_display_name=tier_config.display_name,
        podcasts=PodcastQuota(
            current=quota_summary["podcasts"]["current"], max=quota_summary["podcasts"]["max"]
        ),
        monthly_minutes=MonthlyMinutesQuota(
            used=quota_summary["monthly_minutes"]["used"],
            quota=quota_summary["monthly_minutes"]["quota"],
            remaining=quota_summary["monthly_minutes"]["remaining"],
            percentage_used=quota_summary["monthly_minutes"]["percentage_used"],
        ),
        alacarte_minutes=quota_summary["alacarte_minutes"],
        alacarte_breakdown=alacarte_breakdown,
        billing_period=BillingPeriod(
            start=quota_summary["billing_period"]["start"],
            end=quota_summary["billing_period"]["end"],
        ),
        billing_interval=billing_interval,
        features=TierFeatures(
            can_publish_publicly=tier_config.can_publish_publicly,
            has_analytics=tier_config.has_analytics,
            has_youtube_integration=tier_config.has_youtube_integration,
            has_rss_feeds=tier_config.has_rss_feeds,
        ),
    )


@router.get("/users/me/downgrade-preview", response_model=DowngradePreviewResponse)
async def get_downgrade_preview(
    target_tier: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DowngradePreviewResponse:
    """
    Preview which podcasts would be affected by downgrade.

    **Authenticated endpoint** - Requires valid JWT token.

    Used for downgrade confirmation dialog in frontend.

    Query Parameters:
    - target_tier: Tier to downgrade to (e.g., "free")

    Returns:
    - Current tier
    - Target tier
    - List of podcasts that would be affected
    - Total number of affected podcasts

    Example Response:
    ```json
    {
        "current_tier": "pro",
        "target_tier": "free",
        "total_affected": 2,
        "affected_podcasts": [
            {
                "id": 1,
                "name": "Oldest Podcast",
                "created_at": "2025-01-01T00:00:00Z",
                "is_public": true,
                "will_be_readonly": true,
                "will_be_unpublished": true
            },
            {
                "id": 2,
                "name": "Second Oldest",
                "created_at": "2025-02-01T00:00:00Z",
                "is_public": false,
                "will_be_readonly": true,
                "will_be_unpublished": false
            }
        ]
    }
    ```
    """
    tier_service = TierService(db)
    # Note: notification_service is None - notifications deferred to separate implementation
    # TODO F048: Implement NotificationService with send_downgrade_notification() method
    downgrade_service = DowngradeService(db, tier_service, None)

    # Validate target tier exists
    target_tier_config = await tier_service.get_tier_config(target_tier)
    if not target_tier_config:
        raise HTTPException(status_code=400, detail=f"Invalid target tier: {target_tier}")

    # Get current tier
    current_tier = await tier_service.get_user_tier(current_user.id)

    # Get affected podcasts
    affected_podcasts = await downgrade_service.get_affected_podcasts_preview(
        user_id=current_user.id, target_tier=target_tier
    )

    return DowngradePreviewResponse(
        current_tier=current_tier,
        target_tier=target_tier,
        total_affected=len(affected_podcasts),
        affected_podcasts=[
            AffectedPodcast(
                id=p["id"],
                name=p["name"],
                created_at=p["created_at"],
                is_public=p["is_public"],
                will_be_readonly=p["will_be_readonly"],
                will_be_unpublished=p["will_be_unpublished"],
            )
            for p in affected_podcasts
        ],
    )
