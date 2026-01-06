"""F106: Scheduled Episode Visibility Integration Tests

Integration tests for F106 scheduled episode visibility and deferred notifications.
These tests verify the full flow from episode creation to visibility filtering.
"""

import pytest
from datetime import UTC, datetime, timedelta
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Episode, Podcast
from app.models.associations import UserPodcast
from app.services.episode_service import EpisodeService


@pytest.mark.integration
class TestScheduledEpisodeVisibility:
    """Integration tests for F106 scheduled episode visibility."""

    @pytest.fixture
    async def test_podcast(self, db_session: AsyncSession, test_user):
        """Create a test podcast with owner."""
        from app.models import Podcast

        podcast = Podcast(
            user_id=test_user.user_id,
            title="Test Podcast F106",
            description="Test podcast for scheduled episode visibility",
            status="active",
            target_duration_minutes=15,
            created_date=datetime.now(UTC),
        )
        db_session.add(podcast)
        await db_session.commit()
        await db_session.refresh(podcast)

        # Add owner association
        user_podcast = UserPodcast(
            user_id=test_user.user_id,
            podcast_id=podcast.podcast_id,
            role="owner",
        )
        db_session.add(user_podcast)
        await db_session.commit()

        return podcast

    async def test_full_schedule_visibility_flow(
        self, db_session: AsyncSession, test_podcast
    ):
        """
        Integration test: Full schedule → generation → visibility flow.

        Steps:
        1. Create episode with future published_date
        2. Query as user → episode NOT visible
        3. Update published_date to past
        4. Query as user → episode IS visible
        """
        service = EpisodeService(db_session)

        # Step 1: Create episode with future published_date
        future_time = datetime.now(UTC) + timedelta(hours=1)
        episode = await service.create_episode(
            podcast_id=test_podcast.podcast_id,
            title="Future Episode",
            published_date=future_time,
        )
        await db_session.commit()
        await db_session.refresh(episode)

        assert episode.published_date == future_time
        assert episode.episode_id is not None

        # Step 2: Query as user (should NOT see future episode)
        visible_episodes = await service.get_episodes_for_user(
            podcast_id=test_podcast.podcast_id, include_future=False
        )
        episode_ids = [e.episode_id for e in visible_episodes]
        assert episode.episode_id not in episode_ids, (
            "Future episode should not be visible to users"
        )

        # Step 3: Update to past time
        episode.published_date = datetime.now(UTC) - timedelta(minutes=1)
        await db_session.commit()

        # Step 4: Query again (should now see episode)
        visible_episodes = await service.get_episodes_for_user(
            podcast_id=test_podcast.podcast_id, include_future=False
        )
        episode_ids = [e.episode_id for e in visible_episodes]
        assert episode.episode_id in episode_ids, (
            "Past episode should now be visible to users"
        )

    async def test_admin_sees_future_episodes(
        self, db_session: AsyncSession, test_podcast
    ):
        """Admin query with include_future=True returns future episodes."""
        service = EpisodeService(db_session)

        # Create episode with future published_date
        future_time = datetime.now(UTC) + timedelta(hours=2)
        episode = await service.create_episode(
            podcast_id=test_podcast.podcast_id,
            title="Admin Visible Future Episode",
            published_date=future_time,
        )
        await db_session.commit()
        await db_session.refresh(episode)

        # Query as admin (include_future=True)
        all_episodes = await service.get_episodes_for_user(
            podcast_id=test_podcast.podcast_id, include_future=True
        )
        episode_ids = [e.episode_id for e in all_episodes]
        assert episode.episode_id in episode_ids, (
            "Admin should see future episodes with include_future=True"
        )

    async def test_null_published_date_always_visible(
        self, db_session: AsyncSession, test_podcast
    ):
        """Episodes with NULL published_date are immediately visible."""
        service = EpisodeService(db_session)

        # Create episode with NULL published_date (manual episode)
        episode = await service.create_episode(
            podcast_id=test_podcast.podcast_id,
            title="Immediate Episode",
            published_date=None,  # Should default to NOW()
        )
        await db_session.commit()
        await db_session.refresh(episode)

        # published_date should be set to current time (not NULL)
        assert episode.published_date is not None
        assert episode.published_date <= datetime.now(UTC)

        # Query as user
        visible_episodes = await service.get_episodes_for_user(
            podcast_id=test_podcast.podcast_id, include_future=False
        )
        episode_ids = [e.episode_id for e in visible_episodes]
        assert episode.episode_id in episode_ids, (
            "Episode with past published_date should be visible"
        )

    async def test_mixed_episodes_visibility_filtering(
        self, db_session: AsyncSession, test_podcast
    ):
        """Query correctly filters mix of past, future, and null published_date."""
        service = EpisodeService(db_session)
        now = datetime.now(UTC)

        # Create 3 episodes with different published_dates
        past_episode = await service.create_episode(
            podcast_id=test_podcast.podcast_id,
            title="Past Episode",
            published_date=now - timedelta(hours=1),
        )
        future_episode = await service.create_episode(
            podcast_id=test_podcast.podcast_id,
            title="Future Episode",
            published_date=now + timedelta(hours=1),
        )
        immediate_episode = await service.create_episode(
            podcast_id=test_podcast.podcast_id,
            title="Immediate Episode",
            published_date=None,  # Will be set to NOW()
        )
        await db_session.commit()

        # Query as user (include_future=False)
        visible_episodes = await service.get_episodes_for_user(
            podcast_id=test_podcast.podcast_id, include_future=False
        )
        episode_ids = [e.episode_id for e in visible_episodes]

        # Should see past and immediate, but NOT future
        assert past_episode.episode_id in episode_ids
        assert immediate_episode.episode_id in episode_ids
        assert future_episode.episode_id not in episode_ids

        # Query as admin (include_future=True)
        all_episodes = await service.get_episodes_for_user(
            podcast_id=test_podcast.podcast_id, include_future=True
        )
        all_episode_ids = [e.episode_id for e in all_episodes]

        # Admin should see all 3
        assert len(all_episode_ids) >= 3
        assert past_episode.episode_id in all_episode_ids
        assert future_episode.episode_id in all_episode_ids
        assert immediate_episode.episode_id in all_episode_ids

    async def test_visibility_filter_ordering(
        self, db_session: AsyncSession, test_podcast
    ):
        """Episodes are ordered by published_date DESC NULLS FIRST."""
        service = EpisodeService(db_session)
        now = datetime.now(UTC)

        # Create episodes in non-chronological order
        episode_3 = await service.create_episode(
            podcast_id=test_podcast.podcast_id,
            title="Episode 3",
            published_date=now - timedelta(hours=3),
        )
        episode_1 = await service.create_episode(
            podcast_id=test_podcast.podcast_id,
            title="Episode 1",
            published_date=now - timedelta(hours=1),
        )
        episode_2 = await service.create_episode(
            podcast_id=test_podcast.podcast_id,
            title="Episode 2",
            published_date=now - timedelta(hours=2),
        )
        await db_session.commit()

        # Query as user
        visible_episodes = await service.get_episodes_for_user(
            podcast_id=test_podcast.podcast_id, include_future=False
        )

        # Should be ordered by published_date DESC (newest first)
        assert len(visible_episodes) >= 3
        # Find our episodes in the result
        our_episodes = [
            e
            for e in visible_episodes
            if e.episode_id
            in [episode_1.episode_id, episode_2.episode_id, episode_3.episode_id]
        ]
        assert len(our_episodes) == 3

        # Verify ordering: episode_1 (most recent) should come before episode_3 (oldest)
        episode_1_idx = next(
            i for i, e in enumerate(our_episodes) if e.episode_id == episode_1.episode_id
        )
        episode_3_idx = next(
            i for i, e in enumerate(our_episodes) if e.episode_id == episode_3.episode_id
        )
        assert episode_1_idx < episode_3_idx, (
            "Episodes should be ordered by published_date DESC"
        )

    async def test_trigger_episode_generation_with_published_date(
        self, db_session: AsyncSession, test_podcast
    ):
        """trigger_episode_generation accepts and passes published_date."""
        service = EpisodeService(db_session)
        future_time = datetime.now(UTC) + timedelta(hours=1)

        # Trigger episode generation with published_date
        result = await service.trigger_episode_generation(
            podcast_id=test_podcast.podcast_id, published_date=future_time
        )

        assert "episode_id" in result
        episode_id = result["episode_id"]

        # Verify episode was created with correct published_date
        episode = await db_session.get(Episode, episode_id)
        assert episode is not None
        assert episode.published_date == future_time


@pytest.mark.integration
class TestDeferredNotifications:
    """Integration tests for deferred notification logic."""

    async def test_notification_deferred_for_future_episode(
        self, db_session: AsyncSession, test_podcast
    ):
        """Episodes with future published_date defer notifications."""
        # This test will be implemented after notification deferral logic is added
        pytest.skip("Will implement after notification deferral logic is added")

    async def test_notification_sent_immediately_for_past_episode(
        self, db_session: AsyncSession, test_podcast
    ):
        """Episodes with past/current published_date send notifications immediately."""
        pytest.skip("Will implement after notification deferral logic is added")
