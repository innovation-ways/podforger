"""
Integration tests for scheduled podcast notification flow.

Tests the complete notification flow when scheduled podcasts generate episodes:
1. Schedule creates episode generation task
2. Episode completes audio processing
3. Notification is created for the user
4. User can view notification in the bell dropdown

This tests the F097 Episode Notifications feature integration with scheduling.
"""

from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, patch

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.episode import Episode
from app.models.podcast import Podcast
from app.models.scheduled_task import ScheduledTask
from app.models.user import User
from app.models.user_notification import UserNotification
from app.models.user_preference import UserPreference
from app.services.episode_notification_service import EpisodeNotificationService
from app.services.user_notification_service import UserNotificationService


pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


class TestScheduledPodcastNotifications:
    """Tests for notification flow when scheduled podcasts complete."""

    async def test_episode_completed_creates_notification(
        self, session: AsyncSession
    ):
        """
        Test that completing an episode creates an in-app notification.

        This is the core notification flow:
        1. Episode is generated (from schedule or manual)
        2. EpisodeNotificationService.notify_episode_completed() is called
        3. UserNotification is created in database
        4. User sees notification in NotificationBell dropdown

        Acceptance Criteria:
        - In-app notification created for user
        - Notification has correct type "episode_completed"
        - Notification contains podcast and episode info
        """
        # Create test user
        user = User(
            email=f"scheduled_test_{datetime.now().timestamp()}@example.com",
            first_name="Scheduled",
            last_name="User",
            hashed_password="hashed_password",
            is_verified=True,
            is_active=True,
        )
        session.add(user)
        await session.flush()

        # Create user preferences
        prefs = UserPreference(
            user_id=user.user_id,
            email_on_episode_complete=True,
        )
        session.add(prefs)

        # Create test podcast
        podcast = Podcast(
            title="Scheduled Test Podcast",
            user_id=user.user_id,
            target_duration_minutes=15,
            status="active",
        )
        session.add(podcast)
        await session.flush()

        # Create test episode (simulating one created by schedule)
        episode = Episode(
            podcast_id=podcast.podcast_id,
            episode_number=1,
            title="Scheduled Episode 1",
            status="completed",
            audio_duration_seconds=900,  # 15 minutes
        )
        session.add(episode)
        await session.commit()

        # Trigger notification (this is what audio_tasks.py does)
        notification_service = EpisodeNotificationService(session)
        result = await notification_service.notify_episode_completed(
            user_id=user.user_id,
            podcast_id=podcast.podcast_id,
            podcast_title=podcast.title,
            episode_id=episode.episode_id,
            episode_title=episode.title,
        )

        # Verify notification was created
        assert result["notification_created"] is True

        # Query database to verify notification exists
        stmt = select(UserNotification).where(
            UserNotification.user_id == user.user_id,
            UserNotification.notification_type == "episode_completed",
        )
        query_result = await session.execute(stmt)
        notification = query_result.scalar_one_or_none()

        assert notification is not None
        assert "Scheduled Test Podcast" in notification.title
        assert "Scheduled Episode 1" in notification.message
        assert notification.is_read is False

    async def test_scheduled_podcast_generates_notification_sequence(
        self, session: AsyncSession
    ):
        """
        Test the full sequence from schedule creation to notification.

        This simulates what happens when:
        1. User creates a schedule for their podcast
        2. Schedule runs and creates episode
        3. Episode completes generation
        4. Notification appears in user's notification bell

        Acceptance Criteria:
        - Schedule can be created for a podcast
        - When episode completes, notification is created
        - Notification is linked to correct user and podcast
        """
        from app.models.associations import UserPodcast
        from app.services.task_scheduler import TaskScheduler

        # Create test user
        user = User(
            email=f"sequence_test_{datetime.now().timestamp()}@example.com",
            first_name="Sequence",
            last_name="Tester",
            hashed_password="hashed_password",
            is_verified=True,
            is_active=True,
        )
        session.add(user)
        await session.flush()

        # Create user preferences
        prefs = UserPreference(
            user_id=user.user_id,
            email_on_episode_complete=True,
        )
        session.add(prefs)

        # Create test podcast
        podcast = Podcast(
            title="Daily News Podcast",
            user_id=user.user_id,
            target_duration_minutes=15,
            status="active",
        )
        session.add(podcast)
        await session.flush()

        # Create user-podcast ownership
        user_podcast = UserPodcast(
            user_id=user.user_id,
            podcast_id=podcast.podcast_id,
            role="owner"
        )
        session.add(user_podcast)
        await session.commit()

        # Step 1: Create a schedule for the podcast
        scheduler = TaskScheduler(session)
        schedule_id = await scheduler.create_scheduled_task(
            task_type="episode_generation",
            payload_template={"podcast_id": podcast.podcast_id},
            cron_expression="0 9 * * *",  # Daily at 9am
            description="Daily episode for Daily News Podcast",
        )

        # Verify schedule created
        stmt = select(ScheduledTask).where(ScheduledTask.schedule_id == schedule_id)
        result = await session.execute(stmt)
        schedule = result.scalar_one()
        assert schedule is not None
        assert schedule.task_type == "episode_generation"

        # Step 2: Simulate episode creation (what the task would do)
        episode = Episode(
            podcast_id=podcast.podcast_id,
            episode_number=1,
            title="Daily News - December 29, 2025",
            status="completed",
            audio_duration_seconds=900,
        )
        session.add(episode)
        await session.commit()

        # Step 3: Trigger notification (simulating audio_tasks.py completion)
        notification_service = EpisodeNotificationService(session)
        result = await notification_service.notify_episode_completed(
            user_id=user.user_id,
            podcast_id=podcast.podcast_id,
            podcast_title=podcast.title,
            episode_id=episode.episode_id,
            episode_title=episode.title,
        )

        # Step 4: Verify notification exists
        assert result["notification_created"] is True

        stmt = select(UserNotification).where(
            UserNotification.user_id == user.user_id,
            UserNotification.notification_type == "episode_completed",
        )
        query_result = await session.execute(stmt)
        notification = query_result.scalar_one_or_none()

        assert notification is not None
        assert notification.user_id == user.user_id
        assert "Daily News Podcast" in notification.title
        assert "Daily News - December 29, 2025" in notification.message

    async def test_multiple_scheduled_episodes_create_multiple_notifications(
        self, session: AsyncSession
    ):
        """
        Test that multiple completed episodes create separate notifications.

        When a user has multiple podcasts on schedules, each should generate
        its own notification when episodes complete.

        Acceptance Criteria:
        - Each completed episode creates its own notification
        - Notifications are correctly associated with respective podcasts
        - User can see all notifications in their bell dropdown
        """
        # Create test user
        user = User(
            email=f"multi_test_{datetime.now().timestamp()}@example.com",
            first_name="Multi",
            last_name="User",
            hashed_password="hashed_password",
            is_verified=True,
            is_active=True,
        )
        session.add(user)
        await session.flush()

        # Create user preferences
        prefs = UserPreference(
            user_id=user.user_id,
            email_on_episode_complete=True,
        )
        session.add(prefs)

        # Create two podcasts
        podcast1 = Podcast(
            title="Tech News Daily",
            user_id=user.user_id,
            target_duration_minutes=15,
            status="active",
        )
        podcast2 = Podcast(
            title="Sports Roundup",
            user_id=user.user_id,
            target_duration_minutes=10,
            status="active",
        )
        session.add_all([podcast1, podcast2])
        await session.flush()

        # Create episodes for both podcasts
        episode1 = Episode(
            podcast_id=podcast1.podcast_id,
            episode_number=1,
            title="Tech News Episode",
            status="completed",
            audio_duration_seconds=900,
        )
        episode2 = Episode(
            podcast_id=podcast2.podcast_id,
            episode_number=1,
            title="Sports Episode",
            status="completed",
            audio_duration_seconds=600,
        )
        session.add_all([episode1, episode2])
        await session.commit()

        # Trigger notifications for both episodes
        notification_service = EpisodeNotificationService(session)

        result1 = await notification_service.notify_episode_completed(
            user_id=user.user_id,
            podcast_id=podcast1.podcast_id,
            podcast_title=podcast1.title,
            episode_id=episode1.episode_id,
            episode_title=episode1.title,
        )

        result2 = await notification_service.notify_episode_completed(
            user_id=user.user_id,
            podcast_id=podcast2.podcast_id,
            podcast_title=podcast2.title,
            episode_id=episode2.episode_id,
            episode_title=episode2.title,
        )

        # Verify both notifications created
        assert result1["notification_created"] is True
        assert result2["notification_created"] is True

        # Query all notifications for user
        stmt = select(UserNotification).where(
            UserNotification.user_id == user.user_id,
            UserNotification.notification_type == "episode_completed",
        )
        query_result = await session.execute(stmt)
        notifications = list(query_result.scalars().all())

        assert len(notifications) == 2

        # Verify each notification has correct content
        notification_titles = [n.title for n in notifications]
        assert any("Tech News Daily" in title for title in notification_titles)
        assert any("Sports Roundup" in title for title in notification_titles)

    async def test_notification_unread_count_increments(
        self, session: AsyncSession
    ):
        """
        Test that unread notification count increments correctly.

        The NotificationBell component uses unread count to show
        the badge indicator. This test verifies the count is correct.

        Acceptance Criteria:
        - Unread count starts at 0
        - Each notification increments unread count
        - Count is accurate for multiple notifications
        """
        # Create test user
        user = User(
            email=f"unread_test_{datetime.now().timestamp()}@example.com",
            first_name="Unread",
            last_name="User",
            hashed_password="hashed_password",
            is_verified=True,
            is_active=True,
        )
        session.add(user)
        await session.flush()

        # Create user preferences
        prefs = UserPreference(
            user_id=user.user_id,
            email_on_episode_complete=True,
        )
        session.add(prefs)

        # Create test podcast
        podcast = Podcast(
            title="Count Test Podcast",
            user_id=user.user_id,
            target_duration_minutes=15,
            status="active",
        )
        session.add(podcast)
        await session.flush()
        await session.commit()

        # Get initial unread count
        notification_service = UserNotificationService(session)
        initial_count = await notification_service.get_unread_count(user.user_id)
        assert initial_count == 0

        # Create 3 episodes and trigger notifications
        episode_notification_service = EpisodeNotificationService(session)

        for i in range(3):
            episode = Episode(
                podcast_id=podcast.podcast_id,
                episode_number=i + 1,
                title=f"Episode {i + 1}",
                status="completed",
                audio_duration_seconds=900,
            )
            session.add(episode)
            await session.commit()

            await episode_notification_service.notify_episode_completed(
                user_id=user.user_id,
                podcast_id=podcast.podcast_id,
                podcast_title=podcast.title,
                episode_id=episode.episode_id,
                episode_title=episode.title,
            )

        # Verify unread count is 3
        final_count = await notification_service.get_unread_count(user.user_id)
        assert final_count == 3

    async def test_notification_marked_read_decrements_count(
        self, session: AsyncSession
    ):
        """
        Test that marking notification as read decrements unread count.

        When user clicks on a notification in the bell dropdown,
        it should be marked as read and the count should decrease.

        Acceptance Criteria:
        - Marking notification as read updates is_read flag
        - Unread count decreases accordingly
        """
        # Create test user
        user = User(
            email=f"read_test_{datetime.now().timestamp()}@example.com",
            first_name="Read",
            last_name="User",
            hashed_password="hashed_password",
            is_verified=True,
            is_active=True,
        )
        session.add(user)
        await session.flush()

        # Create user preferences
        prefs = UserPreference(
            user_id=user.user_id,
            email_on_episode_complete=True,
        )
        session.add(prefs)

        # Create test podcast and episode
        podcast = Podcast(
            title="Read Test Podcast",
            user_id=user.user_id,
            target_duration_minutes=15,
            status="active",
        )
        session.add(podcast)
        await session.flush()

        episode = Episode(
            podcast_id=podcast.podcast_id,
            episode_number=1,
            title="Test Episode",
            status="completed",
            audio_duration_seconds=900,
        )
        session.add(episode)
        await session.commit()

        # Create notification
        episode_notification_service = EpisodeNotificationService(session)
        await episode_notification_service.notify_episode_completed(
            user_id=user.user_id,
            podcast_id=podcast.podcast_id,
            podcast_title=podcast.title,
            episode_id=episode.episode_id,
            episode_title=episode.title,
        )

        # Verify unread count is 1
        notification_service = UserNotificationService(session)
        count_before = await notification_service.get_unread_count(user.user_id)
        assert count_before == 1

        # Get the notification and mark it as read
        stmt = select(UserNotification).where(
            UserNotification.user_id == user.user_id,
            UserNotification.notification_type == "episode_completed",
        )
        result = await session.execute(stmt)
        notification = result.scalar_one()

        await notification_service.mark_as_read(notification.notification_id, user.user_id)

        # Verify unread count is 0
        count_after = await notification_service.get_unread_count(user.user_id)
        assert count_after == 0


class TestNotificationBellIntegration:
    """Tests for NotificationBell API integration."""

    async def test_notifications_api_returns_episode_completed(
        self, session: AsyncSession
    ):
        """
        Test that the notifications API returns episode completed notifications.

        The frontend NotificationBell calls GET /api/v1/notifications
        to fetch notifications. This test verifies the response format.

        Acceptance Criteria:
        - API returns episode_completed notifications
        - Response includes notification details
        - Notifications are ordered by created_at descending
        """
        # Create test user
        user = User(
            email=f"api_test_{datetime.now().timestamp()}@example.com",
            first_name="API",
            last_name="User",
            hashed_password="hashed_password",
            is_verified=True,
            is_active=True,
        )
        session.add(user)
        await session.flush()

        # Create user preferences
        prefs = UserPreference(
            user_id=user.user_id,
            email_on_episode_complete=True,
        )
        session.add(prefs)

        # Create test podcast and episode
        podcast = Podcast(
            title="API Test Podcast",
            user_id=user.user_id,
            target_duration_minutes=15,
            status="active",
        )
        session.add(podcast)
        await session.flush()

        episode = Episode(
            podcast_id=podcast.podcast_id,
            episode_number=1,
            title="API Test Episode",
            status="completed",
            audio_duration_seconds=900,
        )
        session.add(episode)
        await session.commit()

        # Create notification via service
        episode_notification_service = EpisodeNotificationService(session)
        await episode_notification_service.notify_episode_completed(
            user_id=user.user_id,
            podcast_id=podcast.podcast_id,
            podcast_title=podcast.title,
            episode_id=episode.episode_id,
            episode_title=episode.title,
        )

        # Query notifications directly (simulating API call)
        notification_service = UserNotificationService(session)
        notifications = await notification_service.get_notifications(
            user_id=user.user_id,
            limit=10,
        )

        assert len(notifications) >= 1
        episode_notification = next(
            (n for n in notifications if n["notification_type"] == "episode_completed"),
            None
        )
        assert episode_notification is not None
        assert "API Test Podcast" in episode_notification["title"]
        assert episode_notification["is_read"] is False


class TestSendEpisodeNotificationTaskIntegration:
    """Integration tests for send_episode_notification_task executor."""

    async def test_task_sends_notification_for_completed_episode(
        self, session: AsyncSession
    ):
        """
        Test that the task executor correctly sends notification for completed episode.

        This tests the actual task function that runs in the worker, ensuring:
        1. Task fetches episode and podcast from database
        2. Passes all required arguments to EpisodeNotificationService
        3. Creates notification in database
        4. Returns success result

        Acceptance Criteria:
        - Task completes successfully for completed episode
        - Notification is created in database
        - Correct podcast title and episode title are used
        """
        from app.tasks.notification_tasks import send_episode_notification_task

        # Create test user
        user = User(
            email=f"task_test_{datetime.now().timestamp()}@example.com",
            first_name="Task",
            last_name="User",
            hashed_password="hashed_password",
            is_verified=True,
            is_active=True,
        )
        session.add(user)
        await session.flush()

        # Create user preferences
        prefs = UserPreference(
            user_id=user.user_id,
            email_on_episode_complete=True,
        )
        session.add(prefs)

        # Create test podcast
        podcast = Podcast(
            title="Task Test Podcast",
            user_id=user.user_id,
            target_duration_minutes=15,
            status="active",
        )
        session.add(podcast)
        await session.flush()

        # Create completed episode
        episode = Episode(
            podcast_id=podcast.podcast_id,
            episode_number=1,
            title="Task Test Episode",
            status="completed",
            audio_duration_seconds=900,
        )
        session.add(episode)
        await session.commit()

        # Execute the task with mocked session maker to use test session
        payload = {
            "episode_id": episode.episode_id,
            "user_id": user.user_id,
            "podcast_id": podcast.podcast_id,
        }

        with patch("app.tasks.notification_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = session
            mock_maker.return_value.__aexit__.return_value = None

            result = await send_episode_notification_task(payload)

        # Verify task succeeded
        assert result["status"] == "success"
        assert result["episode_id"] == episode.episode_id
        assert result["user_id"] == user.user_id

        # Verify notification was created in database
        stmt = select(UserNotification).where(
            UserNotification.user_id == user.user_id,
            UserNotification.notification_type == "episode_completed",
        )
        query_result = await session.execute(stmt)
        notification = query_result.scalar_one_or_none()

        assert notification is not None
        assert "Task Test Podcast" in notification.title
        assert "Task Test Episode" in notification.message

    async def test_task_returns_error_for_missing_episode(
        self, session: AsyncSession
    ):
        """
        Test that task returns error when episode doesn't exist.

        The task should gracefully handle missing episodes without raising
        an exception, returning an error status instead.

        Acceptance Criteria:
        - Task returns status "error" for non-existent episode
        - No exception is raised
        - Error message indicates episode not found
        """
        from app.tasks.notification_tasks import send_episode_notification_task

        # Execute task with non-existent episode, mocking session
        payload = {
            "episode_id": 999999,  # Non-existent
            "user_id": 1,
        }

        with patch("app.tasks.notification_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = session
            mock_maker.return_value.__aexit__.return_value = None

            result = await send_episode_notification_task(payload)

        assert result["status"] == "error"
        assert result["message"] == "Episode not found"

    async def test_task_returns_skipped_for_non_completed_episode(
        self, session: AsyncSession
    ):
        """
        Test that task skips notification for non-completed episodes.

        If an episode is still generating, the notification should not be
        sent yet. Task should return "skipped" status.

        Acceptance Criteria:
        - Task returns status "skipped" for non-completed episode
        - No notification is created
        - Status message indicates episode not completed
        """
        from app.tasks.notification_tasks import send_episode_notification_task

        # Create test user
        user = User(
            email=f"skip_test_{datetime.now().timestamp()}@example.com",
            first_name="Skip",
            last_name="User",
            hashed_password="hashed_password",
            is_verified=True,
            is_active=True,
        )
        session.add(user)
        await session.flush()

        # Create test podcast
        podcast = Podcast(
            title="Skip Test Podcast",
            user_id=user.user_id,
            target_duration_minutes=15,
            status="active",
        )
        session.add(podcast)
        await session.flush()

        # Create episode that's still generating
        episode = Episode(
            podcast_id=podcast.podcast_id,
            episode_number=1,
            title="In Progress Episode",
            status="generating_audio",  # Not completed
            audio_duration_seconds=None,
        )
        session.add(episode)
        await session.commit()

        # Execute the task with mocked session
        payload = {
            "episode_id": episode.episode_id,
            "user_id": user.user_id,
        }

        with patch("app.tasks.notification_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = session
            mock_maker.return_value.__aexit__.return_value = None

            result = await send_episode_notification_task(payload)

        # Verify task was skipped
        assert result["status"] == "skipped"
        assert result["message"] == "Episode not completed"

    async def test_task_uses_episode_title_fallback_when_none(
        self, session: AsyncSession
    ):
        """
        Test that task uses fallback title when episode.title is None.

        Some episodes may not have a title set. The task should use
        a fallback format "Episode {episode_id}" in this case.

        Acceptance Criteria:
        - Task succeeds even with no episode title
        - Notification uses fallback title format
        """
        from app.tasks.notification_tasks import send_episode_notification_task

        # Create test user
        user = User(
            email=f"fallback_test_{datetime.now().timestamp()}@example.com",
            first_name="Fallback",
            last_name="User",
            hashed_password="hashed_password",
            is_verified=True,
            is_active=True,
        )
        session.add(user)
        await session.flush()

        # Create user preferences
        prefs = UserPreference(
            user_id=user.user_id,
            email_on_episode_complete=True,
        )
        session.add(prefs)

        # Create test podcast
        podcast = Podcast(
            title="Fallback Test Podcast",
            user_id=user.user_id,
            target_duration_minutes=15,
            status="active",
        )
        session.add(podcast)
        await session.flush()

        # Create completed episode with no title
        episode = Episode(
            podcast_id=podcast.podcast_id,
            episode_number=1,
            title=None,  # No title
            status="completed",
            audio_duration_seconds=900,
        )
        session.add(episode)
        await session.commit()

        # Execute the task with mocked session
        payload = {
            "episode_id": episode.episode_id,
            "user_id": user.user_id,
        }

        with patch("app.tasks.notification_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = session
            mock_maker.return_value.__aexit__.return_value = None

            result = await send_episode_notification_task(payload)

        # Verify task succeeded
        assert result["status"] == "success"

        # Verify notification was created with fallback title
        stmt = select(UserNotification).where(
            UserNotification.user_id == user.user_id,
            UserNotification.notification_type == "episode_completed",
        )
        query_result = await session.execute(stmt)
        notification = query_result.scalar_one_or_none()

        assert notification is not None
        # Should use fallback format "Episode {episode_id}"
        assert f"Episode {episode.episode_id}" in notification.message
