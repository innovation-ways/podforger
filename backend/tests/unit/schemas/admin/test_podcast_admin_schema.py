"""Unit tests for Admin Podcast CRUD schemas."""

import pytest
from datetime import datetime
from pydantic import ValidationError

from app.schemas.admin.podcast_admin import (
    PodcastAdminCreateRequest,
    PodcastAdminUpdateRequest,
    BulkUpdateRequest,
    PodcastAdminResponse,
    BulkOperationResponse,
)


class TestPodcastAdminCreateRequest:
    """Tests for PodcastAdminCreateRequest schema."""

    def test_valid_create_minimal(self):
        """Test creating podcast with minimal required fields."""
        request = PodcastAdminCreateRequest(
            user_id=1,
            title="Tech News Daily",
            content_area_ids=[1, 2],
        )
        assert request.user_id == 1
        assert request.title == "Tech News Daily"
        assert request.language_code == "en"
        assert request.target_duration_minutes == 15
        assert request.status == "active"
        assert request.episode_frequency == "manual"

    def test_valid_create_full(self):
        """Test creating podcast with all fields."""
        request = PodcastAdminCreateRequest(
            user_id=1,
            title="Tech News",
            description="A tech news podcast",
            language_code="pt-BR",
            target_duration_minutes=30,
            status="active",
            episode_frequency="daily",
            content_area_ids=[1, 2, 3],
            rss_source_ids=[1, 2],
            eligible_host_casters=[1],
            eligible_guest_casters=[2, 3],
        )
        assert request.language_code == "pt-BR"
        assert request.target_duration_minutes == 30

    def test_user_id_must_be_positive(self):
        """Test user_id must be positive."""
        with pytest.raises(ValidationError):
            PodcastAdminCreateRequest(
                user_id=0,
                title="Test",
                content_area_ids=[1],
            )

    def test_title_min_length(self):
        """Test title minimum length."""
        with pytest.raises(ValidationError):
            PodcastAdminCreateRequest(
                user_id=1,
                title="",
                content_area_ids=[1],
            )

    def test_title_max_length(self):
        """Test title maximum length."""
        with pytest.raises(ValidationError):
            PodcastAdminCreateRequest(
                user_id=1,
                title="A" * 201,
                content_area_ids=[1],
            )

    def test_target_duration_min(self):
        """Test target duration minimum."""
        with pytest.raises(ValidationError):
            PodcastAdminCreateRequest(
                user_id=1,
                title="Test",
                target_duration_minutes=4,
                content_area_ids=[1],
            )

    def test_target_duration_max(self):
        """Test target duration maximum."""
        with pytest.raises(ValidationError):
            PodcastAdminCreateRequest(
                user_id=1,
                title="Test",
                target_duration_minutes=121,
                content_area_ids=[1],
            )

    def test_invalid_episode_frequency(self):
        """Test invalid episode frequency is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            PodcastAdminCreateRequest(
                user_id=1,
                title="Test",
                episode_frequency="invalid",
                content_area_ids=[1],
            )
        errors = exc_info.value.errors()
        assert any("episode_frequency" in str(err).lower() for err in errors)

    def test_valid_episode_frequencies(self):
        """Test all valid episode frequencies."""
        for freq in ["daily", "weekly", "weekly_custom", "monthly", "manual"]:
            request = PodcastAdminCreateRequest(
                user_id=1,
                title="Test",
                episode_frequency=freq,
                content_area_ids=[1],
            )
            assert request.episode_frequency == freq

    def test_invalid_status(self):
        """Test invalid status is rejected."""
        with pytest.raises(ValidationError):
            PodcastAdminCreateRequest(
                user_id=1,
                title="Test",
                status="invalid",
                content_area_ids=[1],
            )

    def test_valid_statuses(self):
        """Test valid statuses."""
        for status in ["active", "archived"]:
            request = PodcastAdminCreateRequest(
                user_id=1,
                title="Test",
                status=status,
                content_area_ids=[1],
            )
            assert request.status == status

    def test_content_area_ids_required(self):
        """Test content_area_ids is required and non-empty."""
        with pytest.raises(ValidationError):
            PodcastAdminCreateRequest(
                user_id=1,
                title="Test",
                content_area_ids=[],
            )


class TestPodcastAdminUpdateRequest:
    """Tests for PodcastAdminUpdateRequest schema."""

    def test_all_fields_optional(self):
        """Test all fields are optional."""
        request = PodcastAdminUpdateRequest()
        assert request.title is None
        assert request.description is None
        assert request.language_code is None

    def test_partial_update(self):
        """Test partial update with some fields."""
        request = PodcastAdminUpdateRequest(
            title="Updated Title",
            status="archived",
        )
        assert request.title == "Updated Title"
        assert request.status == "archived"
        assert request.description is None

    def test_title_max_length(self):
        """Test title maximum length on update."""
        with pytest.raises(ValidationError):
            PodcastAdminUpdateRequest(title="A" * 201)

    def test_target_duration_bounds(self):
        """Test target duration bounds on update."""
        with pytest.raises(ValidationError):
            PodcastAdminUpdateRequest(target_duration_minutes=4)

        with pytest.raises(ValidationError):
            PodcastAdminUpdateRequest(target_duration_minutes=121)

    def test_null_values_allowed(self):
        """Test null values are allowed for updates."""
        request = PodcastAdminUpdateRequest(
            content_area_ids=None,
            rss_source_ids=None,
        )
        assert request.content_area_ids is None
        assert request.rss_source_ids is None


class TestBulkUpdateRequest:
    """Tests for BulkUpdateRequest schema."""

    def test_valid_bulk_update(self):
        """Test valid bulk update request."""
        request = BulkUpdateRequest(
            ids=[1, 2, 3],
            status="archived",
        )
        assert request.ids == [1, 2, 3]
        assert request.status == "archived"

    def test_ids_min_length(self):
        """Test ids must have at least one item."""
        with pytest.raises(ValidationError):
            BulkUpdateRequest(ids=[], status="active")

    def test_invalid_status(self):
        """Test invalid status is rejected."""
        with pytest.raises(ValidationError):
            BulkUpdateRequest(ids=[1], status="invalid")


class TestPodcastAdminResponse:
    """Tests for PodcastAdminResponse schema."""

    def test_valid_response(self):
        """Test valid podcast admin response."""
        now = datetime.now()
        response = PodcastAdminResponse(
            podcast_id=1,
            user_id=1,
            title="Tech News Daily",
            description="A tech podcast",
            language_code="en",
            status="active",
            target_duration_minutes=20,
            segment_mix={"totalDurationMinutes": 20},
            episode_frequency="daily",
            publication_schedule={"timeOfDay": "09:00"},
            eligible_host_casters=[1],
            eligible_guest_casters=[2, 3],
            is_active=True,
            created_date=now,
            archived_at=None,
        )
        assert response.podcast_id == 1
        assert response.title == "Tech News Daily"
        assert response.is_active is True

    def test_nullable_fields(self):
        """Test nullable fields."""
        now = datetime.now()
        response = PodcastAdminResponse(
            podcast_id=1,
            user_id=1,
            title="Test",
            description=None,
            language_code="en",
            status="active",
            target_duration_minutes=15,
            segment_mix=None,
            episode_frequency="manual",
            publication_schedule=None,
            is_active=True,
            created_date=now,
            archived_at=None,
        )
        assert response.description is None
        assert response.segment_mix is None


class TestBulkOperationResponse:
    """Tests for BulkOperationResponse schema."""

    def test_success_response(self):
        """Test successful bulk operation response."""
        response = BulkOperationResponse(
            success=True,
            archived=3,
            message="Successfully archived 3 podcasts",
        )
        assert response.success is True
        assert response.archived == 3

    def test_with_updated(self):
        """Test response with updated count."""
        response = BulkOperationResponse(
            success=True,
            updated=5,
            message="Updated 5 podcasts",
        )
        assert response.updated == 5

    def test_nullable_fields(self):
        """Test nullable fields."""
        response = BulkOperationResponse(success=True)
        assert response.updated is None
        assert response.archived is None
        assert response.message is None
