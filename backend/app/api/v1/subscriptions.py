"""
API endpoints for podcast subscriptions (F083).

Provides subscription management, subscription feed, and notification settings.
"""

from typing import Annotated

import structlog
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.subscription import (
    SubscribedPodcast,
    SubscriptionCreate,
    SubscriptionFeedResponse,
    SubscriptionListResponse,
    SubscriptionResponse,
    UnreadCountResponse,
)
from app.services.podcast_subscription_service import PodcastSubscriptionService

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/subscriptions", tags=["subscriptions"])


@router.post(
    "",
    response_model=SubscriptionResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        200: {"description": "Already subscribed", "model": SubscriptionResponse},
        400: {"description": "Cannot subscribe to private or own podcast"},
        404: {"description": "Podcast not found"},
    },
)
async def subscribe_to_podcast(
    data: SubscriptionCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    response: Response,
) -> SubscriptionResponse:
    """
    Subscribe to a public podcast.

    Creates a new subscription or returns existing if already subscribed.
    Returns 201 Created for new subscriptions, 200 OK for existing ones.
    """
    logger.info(
        "subscribe_request",
        user_id=current_user.user_id,
        podcast_id=data.podcast_id,
    )

    service = PodcastSubscriptionService(db)

    # Check for existing active subscription before calling subscribe
    existing = await service.get_subscription(
        user_id=current_user.user_id,
        podcast_id=data.podcast_id,
    )
    already_subscribed = existing is not None and existing.is_active

    try:
        subscription = await service.subscribe(
            user_id=current_user.user_id,
            podcast_id=data.podcast_id,
        )

        # Return 200 OK for existing subscriptions, 201 Created for new ones
        if already_subscribed:
            response.status_code = status.HTTP_200_OK

        return SubscriptionResponse(
            subscription_id=subscription.subscription_id,
            user_id=subscription.user_id,
            podcast_id=subscription.podcast_id,
            is_active=subscription.is_active,
            subscribed_at=subscription.subscribed_at,
            notification_enabled=subscription.notification_enabled,
        )
    except ValueError as e:
        error_msg = str(e).lower()
        if "not found" in error_msg:
            raise HTTPException(status_code=404, detail=str(e)) from None
        raise HTTPException(status_code=400, detail=str(e)) from None


@router.post(
    "/{podcast_id}",
    response_model=SubscriptionResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        200: {"description": "Already subscribed", "model": SubscriptionResponse},
        400: {"description": "Cannot subscribe to private or own podcast"},
        404: {"description": "Podcast not found"},
    },
)
async def subscribe_to_podcast_by_id(
    podcast_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    response: Response,
) -> SubscriptionResponse:
    """
    Subscribe to a public podcast by ID (path parameter).

    Alternative endpoint that accepts podcast_id as path parameter.
    Creates a new subscription or returns existing if already subscribed.
    Returns 201 Created for new subscriptions, 200 OK for existing ones.
    """
    logger.info(
        "subscribe_request_by_id",
        user_id=current_user.user_id,
        podcast_id=podcast_id,
    )

    service = PodcastSubscriptionService(db)

    # Check for existing active subscription before calling subscribe
    existing = await service.get_subscription(
        user_id=current_user.user_id,
        podcast_id=podcast_id,
    )
    already_subscribed = existing is not None and existing.is_active

    try:
        subscription = await service.subscribe(
            user_id=current_user.user_id,
            podcast_id=podcast_id,
        )

        # Return 200 OK for existing subscriptions, 201 Created for new ones
        if already_subscribed:
            response.status_code = status.HTTP_200_OK

        return SubscriptionResponse(
            subscription_id=subscription.subscription_id,
            user_id=subscription.user_id,
            podcast_id=subscription.podcast_id,
            is_active=subscription.is_active,
            subscribed_at=subscription.subscribed_at,
            notification_enabled=subscription.notification_enabled,
        )
    except ValueError as e:
        error_msg = str(e).lower()
        if "not found" in error_msg:
            raise HTTPException(status_code=404, detail=str(e)) from None
        raise HTTPException(status_code=400, detail=str(e)) from None


@router.delete(
    "/{podcast_id}",
    responses={
        200: {"description": "Successfully unsubscribed"},
        404: {"description": "Not subscribed to this podcast"},
    },
)
async def unsubscribe_from_podcast(
    podcast_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict:
    """
    Unsubscribe from a podcast.

    Deactivates the subscription (soft delete).
    """
    logger.info(
        "unsubscribe_request",
        user_id=current_user.user_id,
        podcast_id=podcast_id,
    )

    service = PodcastSubscriptionService(db)
    success = await service.unsubscribe(
        user_id=current_user.user_id,
        podcast_id=podcast_id,
    )

    if not success:
        raise HTTPException(
            status_code=404,
            detail="Not subscribed to this podcast",
        )

    return {"success": True}


@router.get(
    "",
    response_model=SubscriptionListResponse,
)
async def get_subscriptions(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> SubscriptionListResponse:
    """
    Get user's podcast subscriptions.

    Returns paginated list of subscribed podcasts with metadata.
    """
    service = PodcastSubscriptionService(db)
    # Convert limit/offset to page/per_page for service
    page = (offset // limit) + 1 if limit > 0 else 1
    result = await service.get_subscriptions(
        user_id=current_user.user_id,
        page=page,
        per_page=limit,
    )

    subscriptions = [
        SubscribedPodcast(
            subscription_id=item["subscription_id"],
            podcast_id=item["podcast_id"],
            title=item["title"],
            description=item["description"],
            cover_image_url=item["cover_image_url"],
            subscriber_count=item["subscriber_count"],
            episode_count=item["episode_count"],
            latest_episode_date=item["latest_episode_date"],
            subscribed_at=item["subscribed_at"],
            is_active=item["is_active"],
            notification_enabled=item["notification_enabled"],
        )
        for item in result["items"]
    ]

    return SubscriptionListResponse(
        subscriptions=subscriptions,
        total=result["total"],
        limit=limit,
        offset=offset,
    )


@router.get(
    "/feed",
    response_model=SubscriptionFeedResponse,
)
async def get_subscription_feed(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    page: Annotated[int, Query(ge=1)] = 1,
    per_page: Annotated[int, Query(ge=1, le=100, alias="perPage")] = 20,
) -> SubscriptionFeedResponse:
    """
    Get subscription feed.

    Returns recent episodes from subscribed podcasts, ordered by publish date.
    """
    service = PodcastSubscriptionService(db)
    result = await service.get_subscription_feed(
        user_id=current_user.user_id,
        page=page,
        per_page=per_page,
    )

    return SubscriptionFeedResponse(
        items=result["items"],
        total=result["total"],
        page=result["page"],
        per_page=result["per_page"],
        pages=result["pages"],
        has_new_episodes=result["has_new_episodes"],
    )


@router.get(
    "/unread-count",
    response_model=UnreadCountResponse,
)
async def get_unread_count(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> UnreadCountResponse:
    """
    Get count of unread episodes from subscribed podcasts.

    Returns the number of episodes published after the user's last
    feed view for each subscribed podcast.
    """
    service = PodcastSubscriptionService(db)
    unread_count = await service.get_unread_count(user_id=current_user.user_id)

    return UnreadCountResponse(unread_count=unread_count)


@router.patch(
    "/{podcast_id}/notifications",
    responses={
        200: {"description": "Notification settings updated"},
        404: {"description": "Not subscribed to this podcast"},
    },
)
async def update_notification_settings(
    podcast_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    notification_enabled: Annotated[bool, Query(alias="notificationEnabled")] = True,
) -> dict:
    """
    Update notification settings for a subscription.
    """
    service = PodcastSubscriptionService(db)
    success = await service.update_notification_settings(
        user_id=current_user.user_id,
        podcast_id=podcast_id,
        enabled=notification_enabled,
    )

    if not success:
        raise HTTPException(
            status_code=404,
            detail="Not subscribed to this podcast",
        )

    return {"success": True}


@router.get(
    "/{podcast_id}/status",
)
async def check_subscription_status(
    podcast_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict:
    """
    Check if user is subscribed to a podcast.
    """
    service = PodcastSubscriptionService(db)
    is_subscribed = await service.is_subscribed(
        user_id=current_user.user_id,
        podcast_id=podcast_id,
    )

    return {"isSubscribed": is_subscribed}


@router.post(
    "/feed/viewed",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def mark_feed_as_viewed(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> None:
    """
    Mark subscription feed as viewed.

    Updates last_viewed_at for all subscriptions, clearing the "new episodes" indicator.
    """
    service = PodcastSubscriptionService(db)
    await service.mark_feed_as_viewed(user_id=current_user.user_id)
