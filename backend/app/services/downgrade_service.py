"""
DowngradeService: Handle tier downgrade side effects.

Handles:
- Marking excess podcasts as read-only
- Auto-unpublishing public podcasts
- Sending downgrade notifications
"""

from typing import Dict, Any, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.podcast import Podcast
from app.services.tier_service import TierService


class DowngradeService:
    """Service for handling tier downgrade side effects."""

    def __init__(
        self,
        db: AsyncSession,
        tier_service: TierService,
        notification_service: Any
    ):
        """
        Initialize DowngradeService.

        Args:
            db: Async database session
            tier_service: TierService instance for tier configuration
            notification_service: NotificationService instance for user notifications
        """
        self.db = db
        self.tier_service = tier_service
        self.notification_service = notification_service

    async def execute_downgrade(
        self,
        user_id: int,
        from_tier: str,
        to_tier: str
    ) -> Dict[str, Any]:
        """
        Execute downgrade side effects when user moves from higher to lower tier.

        Side Effects:
        1. Mark excess podcasts as read-only (oldest first)
        2. Auto-unpublish excess public podcasts
        3. Send notification to user

        Args:
            user_id: User ID
            from_tier: Previous tier (e.g., 'pro')
            to_tier: New tier (e.g., 'free')

        Returns:
            {
                "marked_readonly": int,  # Number of podcasts marked read-only
                "unpublished": int,      # Number of podcasts unpublished
                "affected_podcasts": List[int]  # Podcast IDs
            }
        """
        # Get new tier configuration
        tier_config = await self.tier_service.get_tier_config(to_tier)

        if not tier_config:
            raise ValueError(f"Tier configuration not found for tier: {to_tier}")

        # If new tier has unlimited podcasts, no action needed
        if tier_config.max_podcasts is None:
            return {
                "marked_readonly": 0,
                "unpublished": 0,
                "affected_podcasts": []
            }

        # Get user's podcasts ordered by creation date (oldest first)
        stmt = (
            select(Podcast)
            .where(Podcast.user_id == user_id)
            .order_by(Podcast.created_date.asc())
        )
        result = await self.db.execute(stmt)
        all_podcasts = list(result.scalars().all())

        total_podcasts = len(all_podcasts)

        # If within limit, no action needed
        if total_podcasts <= tier_config.max_podcasts:
            return {
                "marked_readonly": 0,
                "unpublished": 0,
                "affected_podcasts": []
            }

        # Calculate excess
        excess_count = total_podcasts - tier_config.max_podcasts
        excess_podcasts = all_podcasts[:excess_count]  # Oldest N podcasts

        # Mark as read-only and unpublish if public
        affected_ids = []
        unpublished_count = 0

        for podcast in excess_podcasts:
            podcast.read_only = True

            if podcast.is_public:
                podcast.is_public = False
                unpublished_count += 1

            affected_ids.append(podcast.podcast_id)

        await self.db.commit()

        # Send notification
        if self.notification_service:
            await self.notification_service.send_downgrade_notification(
                user_id=user_id,
                from_tier=from_tier,
                to_tier=to_tier,
                affected_podcast_count=excess_count,
                unpublished_count=unpublished_count
            )

        return {
            "marked_readonly": excess_count,
            "unpublished": unpublished_count,
            "affected_podcasts": affected_ids
        }

    async def get_affected_podcasts_preview(
        self,
        user_id: int,
        target_tier: str
    ) -> List[Dict[str, Any]]:
        """
        Preview which podcasts would be affected by downgrade.

        Used for downgrade confirmation dialog in frontend.

        Args:
            user_id: User ID
            target_tier: Tier user would downgrade to

        Returns:
            List of podcast summaries that would be affected:
            [
                {
                    "id": int,
                    "name": str,
                    "created_at": datetime,
                    "is_public": bool,
                    "will_be_readonly": True,
                    "will_be_unpublished": bool
                },
                ...
            ]
        """
        tier_config = await self.tier_service.get_tier_config(target_tier)

        if not tier_config or tier_config.max_podcasts is None:
            return []

        stmt = (
            select(Podcast)
            .where(Podcast.user_id == user_id)
            .order_by(Podcast.created_date.asc())
        )
        result = await self.db.execute(stmt)
        all_podcasts = list(result.scalars().all())

        total_podcasts = len(all_podcasts)

        if total_podcasts <= tier_config.max_podcasts:
            return []

        excess_count = total_podcasts - tier_config.max_podcasts
        excess_podcasts = all_podcasts[:excess_count]

        preview = []
        for podcast in excess_podcasts:
            preview.append({
                "id": podcast.podcast_id,
                "name": podcast.title,
                "created_at": podcast.created_date,
                "is_public": podcast.is_public,
                "will_be_readonly": True,
                "will_be_unpublished": podcast.is_public
            })

        return preview
