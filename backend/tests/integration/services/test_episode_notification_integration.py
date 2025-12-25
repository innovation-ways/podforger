"""
Integration tests for episode notification service.

Tests against real database to verify:
- Notification creation
- Rate limit tracking
- Config retrieval
- Tier service integration
"""

import pytest
from datetime import datetime, UTC, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.services.episode_notification_service import EpisodeNotificationService
from app.models.user import User
from app.models.user_preference import UserPreference
from app.models.billing import TierConfiguration, Subscription, SubscriptionPlan
from app.models.user_notification import UserNotification
from app.models.email_verification_event import EmailVerificationEvent
from app.models.podforger_config import PodforgerConfig


@pytest.mark.integration
class TestEpisodeNotificationIntegration:
    """Integration tests for EpisodeNotificationService"""

    @pytest.mark.asyncio
    async def test_in_app_notification_created(self, db_session: AsyncSession):
        """Test that in-app notification is created"""
        # Create a test user
        user = User(
            email=f"test_{datetime.now().timestamp()}@example.com",
            first_name="Test",
            last_name="User",
            hashed_password="hashed_password",
            is_verified=True,
        )
        db_session.add(user)
        await db_session.flush()

        # Create user preferences
        prefs = UserPreference(
            user_id=user.user_id,
            email_on_episode_complete=True,
        )
        db_session.add(prefs)
        await db_session.commit()

        # Create notification service
        service = EpisodeNotificationService(db_session)

        # Send notification
        result = await service.notify_episode_completed(
            user_id=user.user_id,
            podcast_id=1,
            podcast_title="Test Podcast",
            episode_id=100,
            episode_title="Test Episode",
        )

        # Verify notification was created
        assert result["notification_created"] is True

        # Query database to verify
        stmt = select(UserNotification).where(
            UserNotification.user_id == user.user_id,
            UserNotification.notification_type == "episode_completed",
        )
        query_result = await db_session.execute(stmt)
        notification = query_result.scalar_one_or_none()

        assert notification is not None
        assert "Test Podcast" in notification.title
        assert "Test Episode" in notification.message

    @pytest.mark.asyncio
    async def test_free_user_no_email(self, db_session: AsyncSession):
        """Test that free users don't receive emails"""
        # Create free tier configuration
        tier = TierConfiguration(
            tier_name="free_test",
            display_name="Free Test",
            monthly_minutes_quota=60,
            max_episode_duration_minutes=15,
            retention_days=30,
            sort_order=0,
        )
        db_session.add(tier)
        await db_session.flush()

        # Create free subscription plan
        plan = SubscriptionPlan(
            name="free_test_plan",
            display_name="Free Test Plan",
            price_cents=0,
            monthly_minutes=60,
        )
        db_session.add(plan)
        await db_session.flush()

        # Create test user
        user = User(
            email=f"free_{datetime.now().timestamp()}@example.com",
            first_name="Free",
            last_name="User",
            hashed_password="hashed_password",
            is_verified=True,
        )
        db_session.add(user)
        await db_session.flush()

        # Create subscription for free tier
        subscription = Subscription(
            user_id=user.user_id,
            plan_id=plan.plan_id,
            stripe_customer_id=f"cus_test_{user.user_id}",
            tier="free",
            status="active",
            current_period_start=datetime.now(UTC),
            current_period_end=datetime.now(UTC) + timedelta(days=30),
        )
        db_session.add(subscription)

        # Create user preferences
        prefs = UserPreference(
            user_id=user.user_id,
            email_on_episode_complete=True,  # Preference is enabled but tier is free
        )
        db_session.add(prefs)
        await db_session.commit()

        # Create notification service
        service = EpisodeNotificationService(db_session)

        # Send notification
        result = await service.notify_episode_completed(
            user_id=user.user_id,
            podcast_id=1,
            podcast_title="Test Podcast",
            episode_id=100,
            episode_title="Test Episode",
        )

        # Verify notification created but email not sent
        assert result["notification_created"] is True
        assert result["email_sent"] is False
        assert result["email_skipped_reason"] == "free_tier"

    @pytest.mark.asyncio
    async def test_rate_limit_tracking(self, db_session: AsyncSession):
        """Test that rate limiting works with database tracking"""
        # Create pro tier configuration
        tier = TierConfiguration(
            tier_name="pro_test",
            display_name="Pro Test",
            monthly_minutes_quota=300,
            max_episode_duration_minutes=60,
            retention_days=365,
            sort_order=2,
        )
        db_session.add(tier)
        await db_session.flush()

        # Create pro subscription plan
        plan = SubscriptionPlan(
            name="pro_test_plan",
            display_name="Pro Test Plan",
            price_cents=1999,
            monthly_minutes=300,
        )
        db_session.add(plan)
        await db_session.flush()

        # Create test user with pro tier
        user = User(
            email=f"pro_{datetime.now().timestamp()}@example.com",
            first_name="Pro",
            last_name="User",
            hashed_password="hashed_password",
            is_verified=True,
        )
        db_session.add(user)
        await db_session.flush()

        # Create subscription for pro tier
        subscription = Subscription(
            user_id=user.user_id,
            plan_id=plan.plan_id,
            stripe_customer_id=f"cus_test_{user.user_id}",
            tier="pro",
            status="active",
            current_period_start=datetime.now(UTC),
            current_period_end=datetime.now(UTC) + timedelta(days=30),
        )
        db_session.add(subscription)

        # Create user preferences
        prefs = UserPreference(
            user_id=user.user_id,
            email_on_episode_complete=True,
        )
        db_session.add(prefs)

        # Create 5 existing email events (at daily limit)
        today_start = datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
        for i in range(5):
            event = EmailVerificationEvent(
                user_id=user.user_id,
                email_address=user.email,
                event_type="episode_completed_email_sent",
                event_status="success",
                created_at=today_start + timedelta(hours=i),
            )
            db_session.add(event)

        await db_session.commit()

        # Create notification service
        service = EpisodeNotificationService(db_session)

        # Try to send notification - should be rate limited
        result = await service.notify_episode_completed(
            user_id=user.user_id,
            podcast_id=1,
            podcast_title="Test Podcast",
            episode_id=100,
            episode_title="Test Episode",
        )

        # Verify notification created but email rate limited
        assert result["notification_created"] is True
        assert result["email_sent"] is False
        assert result["email_skipped_reason"] == "rate_limited"

    @pytest.mark.asyncio
    async def test_config_retrieval(self, db_session: AsyncSession):
        """Test that daily limit config is retrieved correctly"""
        # Verify config exists
        stmt = select(PodforgerConfig).where(
            PodforgerConfig.module == "notifications",
            PodforgerConfig.config_key == "episode_complete_email_daily_limit",
        )
        result = await db_session.execute(stmt)
        config = result.scalar_one_or_none()

        assert config is not None
        assert config.typed_value == 5  # Default from seed

    @pytest.mark.asyncio
    async def test_preference_disabled(self, db_session: AsyncSession):
        """Test that email not sent when preference disabled"""
        # Create pro tier configuration
        tier = TierConfiguration(
            tier_name="pro_test2",
            display_name="Pro Test 2",
            monthly_minutes_quota=300,
            max_episode_duration_minutes=60,
            retention_days=365,
            sort_order=2,
        )
        db_session.add(tier)
        await db_session.flush()

        # Create pro subscription plan
        plan = SubscriptionPlan(
            name="pro_test_plan2",
            display_name="Pro Test Plan 2",
            price_cents=1999,
            monthly_minutes=300,
        )
        db_session.add(plan)
        await db_session.flush()

        # Create test user with pro tier
        user = User(
            email=f"pro_no_email_{datetime.now().timestamp()}@example.com",
            first_name="Pro",
            last_name="User",
            hashed_password="hashed_password",
            is_verified=True,
        )
        db_session.add(user)
        await db_session.flush()

        # Create subscription for pro tier
        subscription = Subscription(
            user_id=user.user_id,
            plan_id=plan.plan_id,
            stripe_customer_id=f"cus_test_{user.user_id}",
            tier="pro",
            status="active",
            current_period_start=datetime.now(UTC),
            current_period_end=datetime.now(UTC) + timedelta(days=30),
        )
        db_session.add(subscription)

        # Create user preferences with email disabled
        prefs = UserPreference(
            user_id=user.user_id,
            email_on_episode_complete=False,  # Disabled
        )
        db_session.add(prefs)
        await db_session.commit()

        # Create notification service
        service = EpisodeNotificationService(db_session)

        # Send notification
        result = await service.notify_episode_completed(
            user_id=user.user_id,
            podcast_id=1,
            podcast_title="Test Podcast",
            episode_id=100,
            episode_title="Test Episode",
        )

        # Verify notification created but email not sent
        assert result["notification_created"] is True
        assert result["email_sent"] is False
        assert result["email_skipped_reason"] == "preference_disabled"
