"""Unit tests for Admin Episodes CRUD schemas."""

import pytest
from datetime import datetime
from pydantic import ValidationError

from app.schemas.admin.episodes import (
    EpisodeCreateRequest,
    EpisodeUpdateRequest,
    StateTransitionRequest,
    BulkStateUpdateRequest,
    BulkDeleteRequest,
    EpisodeResponse,
    EpisodeListResponse,
    BulkOperationResponse,
    StateTransitionResponse,
)


class TestEpisodeCreateRequest:
    """Tests for EpisodeCreateRequest schema."""

    def test_valid_create_minimal(self):
        """Test creating episode with minimal fields."""
        request = EpisodeCreateRequest(podcastId=123)
        assert request.podcast_id == 123
        assert request.episode_number is None
        assert request.title is None
        assert request.status == "pending"

    def test_valid_create_full(self):
        """Test creating episode with all fields."""
        request = EpisodeCreateRequest(
            podcastId=123,
            episodeNumber=42,
            title="Tech News - November 7, 2025",
            status="pending",
        )
        assert request.podcast_id == 123
        assert request.episode_number == 42
        assert request.title == "Tech News - November 7, 2025"

    def test_podcast_id_must_be_positive(self):
        """Test podcast_id must be positive."""
        with pytest.raises(ValidationError):
            EpisodeCreateRequest(podcastId=0)

    def test_episode_number_must_be_positive(self):
        """Test episode_number must be positive if provided."""
        with pytest.raises(ValidationError):
            EpisodeCreateRequest(podcastId=1, episodeNumber=0)

    def test_title_max_length(self):
        """Test title maximum length."""
        with pytest.raises(ValidationError):
            EpisodeCreateRequest(podcastId=1, title="A" * 201)

    def test_valid_statuses(self):
        """Test valid status values."""
        for status in ["pending", "generating_content"]:
            request = EpisodeCreateRequest(podcastId=1, status=status)
            assert request.status == status

    def test_invalid_status(self):
        """Test invalid status is rejected."""
        with pytest.raises(ValidationError):
            EpisodeCreateRequest(podcastId=1, status="completed")


class TestEpisodeUpdateRequest:
    """Tests for EpisodeUpdateRequest schema."""

    def test_all_fields_optional(self):
        """Test all fields are optional."""
        request = EpisodeUpdateRequest()
        assert request.title is None
        assert request.description is None
        assert request.status is None

    def test_partial_update(self):
        """Test partial update."""
        request = EpisodeUpdateRequest(title="Updated Title")
        assert request.title == "Updated Title"
        assert request.description is None

    def test_title_max_length(self):
        """Test title maximum length."""
        with pytest.raises(ValidationError):
            EpisodeUpdateRequest(title="A" * 201)


class TestStateTransitionRequest:
    """Tests for StateTransitionRequest schema."""

    def test_valid_transition(self):
        """Test valid state transition request."""
        request = StateTransitionRequest(
            newState="pending",
            reason="Manually restarting due to infrastructure issue",
        )
        assert request.new_state == "pending"
        assert request.reason == "Manually restarting due to infrastructure issue"

    def test_all_valid_states(self):
        """Test all valid state values."""
        valid_states = [
            "pending",
            "generating_content",
            "generating_topics",
            "writing_script",
            "generating_audio",
            "processing_audio",
            "concatenating_audio",
            "completed",
            "failed",
            "cancelled",
            "archived",
        ]
        for state in valid_states:
            request = StateTransitionRequest(newState=state)
            assert request.new_state == state

    def test_invalid_state(self):
        """Test invalid state is rejected."""
        with pytest.raises(ValidationError):
            StateTransitionRequest(newState="invalid")

    def test_reason_optional(self):
        """Test reason is optional."""
        request = StateTransitionRequest(newState="pending")
        assert request.reason is None

    def test_reason_max_length(self):
        """Test reason maximum length."""
        with pytest.raises(ValidationError):
            StateTransitionRequest(newState="pending", reason="A" * 501)


class TestBulkStateUpdateRequest:
    """Tests for BulkStateUpdateRequest schema."""

    def test_valid_bulk_update(self):
        """Test valid bulk state update."""
        request = BulkStateUpdateRequest(
            episodeIds=[1, 2, 3, 4, 5],
            newState="archived",
            reason="Archiving old episodes",
        )
        assert request.episode_ids == [1, 2, 3, 4, 5]
        assert request.new_state == "archived"

    def test_episode_ids_min_length(self):
        """Test episode_ids must have at least one item."""
        with pytest.raises(ValidationError):
            BulkStateUpdateRequest(episodeIds=[], newState="archived")

    def test_episode_ids_max_length(self):
        """Test episode_ids maximum length."""
        with pytest.raises(ValidationError):
            BulkStateUpdateRequest(
                episodeIds=list(range(1, 102)),
                newState="archived",
            )

    def test_episode_ids_must_be_positive(self):
        """Test all episode_ids must be positive."""
        with pytest.raises(ValidationError) as exc_info:
            BulkStateUpdateRequest(episodeIds=[1, 2, 0], newState="archived")
        errors = exc_info.value.errors()
        assert any("positive" in str(err).lower() for err in errors)

    def test_episode_ids_must_be_unique(self):
        """Test episode_ids must be unique."""
        with pytest.raises(ValidationError) as exc_info:
            BulkStateUpdateRequest(episodeIds=[1, 2, 1], newState="archived")
        errors = exc_info.value.errors()
        assert any("unique" in str(err).lower() for err in errors)

    def test_valid_bulk_states(self):
        """Test valid bulk state values."""
        for state in ["cancelled", "archived", "pending", "failed"]:
            request = BulkStateUpdateRequest(episodeIds=[1], newState=state)
            assert request.new_state == state

    def test_invalid_bulk_state(self):
        """Test states not allowed for bulk operations."""
        with pytest.raises(ValidationError) as exc_info:
            BulkStateUpdateRequest(episodeIds=[1], newState="completed")
        errors = exc_info.value.errors()
        # Pattern constraint validates - error is on newState field (alias)
        assert len(errors) > 0
        assert any(err.get("loc") == ("newState",) for err in errors)


class TestBulkDeleteRequest:
    """Tests for BulkDeleteRequest schema."""

    def test_valid_bulk_delete(self):
        """Test valid bulk delete request."""
        request = BulkDeleteRequest(episodeIds=[5, 6, 7])
        assert request.episode_ids == [5, 6, 7]

    def test_episode_ids_min_length(self):
        """Test episode_ids must have at least one item."""
        with pytest.raises(ValidationError):
            BulkDeleteRequest(episodeIds=[])

    def test_episode_ids_max_length(self):
        """Test episode_ids maximum length."""
        with pytest.raises(ValidationError):
            BulkDeleteRequest(episodeIds=list(range(1, 102)))

    def test_episode_ids_must_be_positive(self):
        """Test all episode_ids must be positive."""
        with pytest.raises(ValidationError):
            BulkDeleteRequest(episodeIds=[1, -1, 3])

    def test_episode_ids_must_be_unique(self):
        """Test episode_ids must be unique."""
        with pytest.raises(ValidationError):
            BulkDeleteRequest(episodeIds=[1, 2, 2])


class TestEpisodeResponse:
    """Tests for EpisodeResponse schema."""

    def test_valid_response(self):
        """Test valid episode response."""
        now = datetime.now()
        response = EpisodeResponse(
            episode_id=456,
            podcast_id=123,
            episode_number=42,
            title="Tech News - November 7, 2025",
            description="Latest tech news",
            status="completed",
            audio_file_path="/storage/episodes/456/final.mp3",
            audio_duration_seconds=900,
            audio_file_size_bytes=14500000,
            created_date=now,
            updated_at=now,
        )
        assert response.id == 456
        assert response.podcast_id == 123
        assert response.status == "completed"

    def test_nullable_fields(self):
        """Test nullable fields."""
        now = datetime.now()
        response = EpisodeResponse(
            episode_id=1,
            podcast_id=1,
            episode_number=1,
            title=None,
            description=None,
            status="pending",
            audio_file_path=None,
            audio_duration_seconds=None,
            audio_file_size_bytes=None,
            created_date=now,
            updated_at=now,
        )
        assert response.title is None
        assert response.duration_seconds is None

    def test_serialization_aliases(self):
        """Test serialization uses correct aliases."""
        now = datetime.now()
        response = EpisodeResponse(
            episode_id=1,
            podcast_id=1,
            episode_number=1,
            status="pending",
            created_date=now,
            updated_at=now,
        )
        data = response.model_dump(by_alias=True)
        assert "podcastId" in data
        assert "episodeNumber" in data
        assert "createdAt" in data


class TestEpisodeListResponse:
    """Tests for EpisodeListResponse schema."""

    def test_valid_list_response(self):
        """Test valid list response."""
        now = datetime.now()
        episodes = [
            EpisodeResponse(
                episode_id=1,
                podcast_id=1,
                episode_number=1,
                status="completed",
                created_date=now,
                updated_at=now,
            )
        ]
        response = EpisodeListResponse(
            data=episodes,
            total=150,
            page=0,
            page_size=25,
        )
        assert len(response.data) == 1
        assert response.total == 150

    def test_empty_list(self):
        """Test empty list response."""
        response = EpisodeListResponse(
            data=[],
            total=0,
            page=0,
            page_size=25,
        )
        assert len(response.data) == 0


class TestBulkOperationResponse:
    """Tests for BulkOperationResponse schema."""

    def test_valid_response(self):
        """Test valid bulk operation response."""
        response = BulkOperationResponse(
            success=True,
            affected_count=5,
            episode_ids=[10, 11, 12, 13, 14],
        )
        assert response.success is True
        assert response.affected_count == 5
        assert len(response.episode_ids) == 5


class TestStateTransitionResponse:
    """Tests for StateTransitionResponse schema."""

    def test_valid_response(self):
        """Test valid state transition response."""
        now = datetime.now()
        episode = EpisodeResponse(
            episode_id=1,
            podcast_id=1,
            episode_number=1,
            status="pending",
            created_date=now,
            updated_at=now,
        )
        response = StateTransitionResponse(
            episode=episode,
            previous_state="failed",
            transition_reason="Manually retrying",
        )
        assert response.previous_state == "failed"
        assert response.transition_reason == "Manually retrying"

    def test_nullable_reason(self):
        """Test nullable transition_reason."""
        now = datetime.now()
        episode = EpisodeResponse(
            episode_id=1,
            podcast_id=1,
            episode_number=1,
            status="pending",
            created_date=now,
            updated_at=now,
        )
        response = StateTransitionResponse(
            episode=episode,
            previous_state="failed",
            transition_reason=None,
        )
        assert response.transition_reason is None
