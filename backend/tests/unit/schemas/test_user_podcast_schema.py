"""Unit tests for User Podcast Management schemas."""

import pytest
from datetime import datetime
from pydantic import ValidationError

from app.schemas.user_podcast import (
    UserPodcastSummary,
    UserPodcastListResponse,
    PodcastPrivacyUpdate,
    CollaboratorAdd,
    CollaboratorUpdate,
    Collaborator,
    PodcastStats,
    DashboardRecentEpisode,
    UserDashboard,
    MonthlyStatsResponse,
)


class TestUserPodcastSummary:
    """Tests for UserPodcastSummary schema."""

    def test_valid_summary(self):
        """Test creating valid podcast summary."""
        now = datetime.now()
        summary = UserPodcastSummary(
            podcast_id=1,
            title="Tech News Daily",
            description="A daily tech podcast",
            language_code="en",
            target_duration_minutes=20,
            topic_focus="Technology",
            is_public=True,
            user_role="owner",
            created_at=now,
        )
        assert summary.podcast_id == 1
        assert summary.title == "Tech News Daily"
        assert summary.user_role == "owner"

    def test_nullable_description(self):
        """Test description can be null."""
        now = datetime.now()
        summary = UserPodcastSummary(
            podcast_id=1,
            title="Podcast",
            description=None,
            language_code="en",
            target_duration_minutes=15,
            is_public=False,
            user_role="editor",
            created_at=now,
        )
        assert summary.description is None

    def test_nullable_topic_focus(self):
        """Test topic_focus can be null."""
        now = datetime.now()
        summary = UserPodcastSummary(
            podcast_id=1,
            title="Podcast",
            description="Description",
            language_code="en",
            target_duration_minutes=15,
            topic_focus=None,
            is_public=True,
            user_role="viewer",
            created_at=now,
        )
        assert summary.topic_focus is None

    def test_user_roles_valid(self):
        """Test all valid user roles are accepted."""
        now = datetime.now()
        for role in ["owner", "editor", "viewer"]:
            summary = UserPodcastSummary(
                podcast_id=1,
                title="Podcast",
                description=None,
                language_code="en",
                target_duration_minutes=15,
                is_public=True,
                user_role=role,
                created_at=now,
            )
            assert summary.user_role == role

    def test_invalid_user_role_rejected(self):
        """Test invalid user role is rejected."""
        now = datetime.now()
        with pytest.raises(ValidationError):
            UserPodcastSummary(
                podcast_id=1,
                title="Podcast",
                description=None,
                language_code="en",
                target_duration_minutes=15,
                is_public=True,
                user_role="invalid",
                created_at=now,
            )

    def test_serialization_aliases(self):
        """Test serialization uses correct aliases."""
        now = datetime.now()
        summary = UserPodcastSummary(
            podcast_id=1,
            title="Test",
            description=None,
            language_code="en",
            target_duration_minutes=15,
            is_public=True,
            user_role="owner",
            created_at=now,
        )
        data = summary.model_dump(by_alias=True)
        assert "podcastId" in data
        assert "languageCode" in data
        assert "targetDurationMinutes" in data
        assert "isPublic" in data
        assert "userRole" in data
        assert "createdAt" in data


class TestUserPodcastListResponse:
    """Tests for UserPodcastListResponse schema."""

    def test_valid_list_response(self):
        """Test creating list response with items."""
        now = datetime.now()
        items = [
            UserPodcastSummary(
                podcast_id=1,
                title="Podcast 1",
                description=None,
                language_code="en",
                target_duration_minutes=15,
                is_public=True,
                user_role="owner",
                created_at=now,
            ),
        ]
        response = UserPodcastListResponse(items=items, total=1)
        assert len(response.items) == 1
        assert response.total == 1

    def test_empty_list(self):
        """Test empty list response."""
        response = UserPodcastListResponse(items=[], total=0)
        assert len(response.items) == 0
        assert response.total == 0


class TestPodcastPrivacyUpdate:
    """Tests for PodcastPrivacyUpdate schema."""

    def test_set_public(self):
        """Test setting podcast to public."""
        update = PodcastPrivacyUpdate(isPublic=True)
        assert update.is_public is True

    def test_set_private(self):
        """Test setting podcast to private."""
        update = PodcastPrivacyUpdate(isPublic=False)
        assert update.is_public is False

    def test_snake_case_input(self):
        """Test snake_case input works."""
        update = PodcastPrivacyUpdate(is_public=True)
        assert update.is_public is True


class TestCollaboratorAdd:
    """Tests for CollaboratorAdd schema."""

    def test_valid_collaborator_add(self):
        """Test adding collaborator with valid data."""
        add = CollaboratorAdd(userId=5, role="editor")
        assert add.user_id == 5
        assert add.role == "editor"

    def test_all_roles_valid(self):
        """Test all valid roles are accepted."""
        for role in ["owner", "editor", "viewer"]:
            add = CollaboratorAdd(userId=1, role=role)
            assert add.role == role

    def test_invalid_role_rejected(self):
        """Test invalid role is rejected."""
        with pytest.raises(ValidationError):
            CollaboratorAdd(userId=1, role="admin")

    def test_snake_case_input(self):
        """Test snake_case input works."""
        add = CollaboratorAdd(user_id=1, role="viewer")
        assert add.user_id == 1


class TestCollaboratorUpdate:
    """Tests for CollaboratorUpdate schema."""

    def test_valid_update(self):
        """Test valid collaborator update."""
        update = CollaboratorUpdate(role="editor")
        assert update.role == "editor"

    def test_all_roles_valid(self):
        """Test all valid roles are accepted."""
        for role in ["owner", "editor", "viewer"]:
            update = CollaboratorUpdate(role=role)
            assert update.role == role

    def test_invalid_role_rejected(self):
        """Test invalid role is rejected."""
        with pytest.raises(ValidationError):
            CollaboratorUpdate(role="invalid")


class TestCollaborator:
    """Tests for Collaborator response schema."""

    def test_valid_collaborator(self):
        """Test valid collaborator response."""
        collab = Collaborator(user_id=1, username="johndoe", role="editor")
        assert collab.user_id == 1
        assert collab.username == "johndoe"
        assert collab.role == "editor"

    def test_serialization_aliases(self):
        """Test serialization uses correct aliases."""
        collab = Collaborator(user_id=1, username="user", role="viewer")
        data = collab.model_dump(by_alias=True)
        assert "userId" in data


class TestPodcastStats:
    """Tests for PodcastStats schema."""

    def test_valid_stats(self):
        """Test valid podcast stats."""
        now = datetime.now()
        stats = PodcastStats(
            episode_count=10,
            total_duration_minutes=150,
            last_episode_date=now,
            subscriber_count=100,
        )
        assert stats.episode_count == 10
        assert stats.total_duration_minutes == 150
        assert stats.subscriber_count == 100

    def test_null_last_episode_date(self):
        """Test last_episode_date can be null."""
        stats = PodcastStats(
            episode_count=0,
            total_duration_minutes=0,
            last_episode_date=None,
            subscriber_count=0,
        )
        assert stats.last_episode_date is None

    def test_serialization_aliases(self):
        """Test serialization uses correct aliases."""
        stats = PodcastStats(
            episode_count=5,
            total_duration_minutes=100,
            last_episode_date=None,
            subscriber_count=50,
        )
        data = stats.model_dump(by_alias=True)
        assert "episodeCount" in data
        assert "totalDurationMinutes" in data
        assert "lastEpisodeDate" in data
        assert "subscriberCount" in data


class TestDashboardRecentEpisode:
    """Tests for DashboardRecentEpisode schema."""

    def test_valid_recent_episode(self):
        """Test valid recent episode data."""
        now = datetime.now()
        episode = DashboardRecentEpisode(
            episode_id=1,
            title="Episode 1",
            created_date=now,
            podcast_id=5,
            podcast_title="Tech News",
        )
        assert episode.episode_id == 1
        assert episode.title == "Episode 1"
        assert episode.podcast_title == "Tech News"

    def test_nullable_title(self):
        """Test title can be null."""
        now = datetime.now()
        episode = DashboardRecentEpisode(
            episode_id=1,
            title=None,
            created_date=now,
            podcast_id=5,
            podcast_title="Podcast",
        )
        assert episode.title is None

    def test_serialization_aliases(self):
        """Test serialization uses correct aliases."""
        now = datetime.now()
        episode = DashboardRecentEpisode(
            episode_id=1,
            title="Test",
            created_date=now,
            podcast_id=5,
            podcast_title="Test Podcast",
        )
        data = episode.model_dump(by_alias=True)
        assert "episodeId" in data
        assert "createdDate" in data
        assert "podcastId" in data
        assert "podcastTitle" in data


class TestUserDashboard:
    """Tests for UserDashboard schema."""

    def test_valid_dashboard(self):
        """Test valid dashboard data."""
        now = datetime.now()
        recent = [
            DashboardRecentEpisode(
                episode_id=1,
                title="Episode",
                created_date=now,
                podcast_id=1,
                podcast_title="Podcast",
            )
        ]
        dashboard = UserDashboard(
            total_podcasts=5,
            public_podcasts=3,
            total_episodes=50,
            recent_episodes=recent,
        )
        assert dashboard.total_podcasts == 5
        assert dashboard.public_podcasts == 3
        assert dashboard.total_episodes == 50
        assert len(dashboard.recent_episodes) == 1

    def test_empty_recent_episodes(self):
        """Test dashboard with no recent episodes."""
        dashboard = UserDashboard(
            total_podcasts=0,
            public_podcasts=0,
            total_episodes=0,
            recent_episodes=[],
        )
        assert len(dashboard.recent_episodes) == 0


class TestMonthlyStatsResponse:
    """Tests for MonthlyStatsResponse schema."""

    def test_valid_monthly_stats(self):
        """Test valid monthly stats."""
        now = datetime.now()
        stats = MonthlyStatsResponse(
            episodes_count=10,
            total_minutes=500,
            active_podcasts=3,
            period_start=now,
            period_end=now,
        )
        assert stats.episodes_count == 10
        assert stats.total_minutes == 500
        assert stats.active_podcasts == 3

    def test_serialization_aliases(self):
        """Test serialization uses correct aliases."""
        now = datetime.now()
        stats = MonthlyStatsResponse(
            episodes_count=5,
            total_minutes=200,
            active_podcasts=2,
            period_start=now,
            period_end=now,
        )
        data = stats.model_dump(by_alias=True)
        assert "episodesCount" in data
        assert "totalMinutes" in data
        assert "activePodcasts" in data
        assert "periodStart" in data
        assert "periodEnd" in data

    def test_snake_case_input(self):
        """Test snake_case input works (schema uses serialization_alias only for output)."""
        now = datetime.now()
        stats = MonthlyStatsResponse(
            episodes_count=5,
            total_minutes=200,
            active_podcasts=2,
            period_start=now,
            period_end=now,
        )
        assert stats.episodes_count == 5
        assert stats.total_minutes == 200
