"""
Unit tests for EpisodeSubSegment model (F111).

Tests the EpisodeSubSegment model used for parallel TTS processing
of news segments.
"""

import pytest

from app.models.episode_sub_segment import (
    EpisodeSubSegment,
    SubSegmentStatus,
    SubSegmentType,
)


class TestEpisodeSubSegmentModel:
    """Tests for EpisodeSubSegment model."""

    def test_create_sub_segment_with_minimal_data(self):
        """Create sub-segment with minimum required fields."""
        sub_segment = EpisodeSubSegment(
            segment_id=1,
            sub_segment_order=0,
            sub_segment_type=SubSegmentType.ARTICLE.value,
            script_text="Test script content",
            status=SubSegmentStatus.PENDING.value,  # Explicit status for unit test
        )

        assert sub_segment.segment_id == 1
        assert sub_segment.sub_segment_order == 0
        assert sub_segment.sub_segment_type == "article"
        assert sub_segment.script_text == "Test script content"
        assert sub_segment.status == "pending"
        assert sub_segment.article_id is None
        assert sub_segment.audio_file_path is None
        assert sub_segment.audio_duration_seconds is None
        assert sub_segment.error_message is None

    def test_create_sub_segment_with_article_reference(self):
        """Create article sub-segment with article_id reference."""
        sub_segment = EpisodeSubSegment(
            segment_id=1,
            sub_segment_order=1,
            sub_segment_type=SubSegmentType.ARTICLE.value,
            script_text="Article content about technology.",
            article_id=100,
        )

        assert sub_segment.article_id == 100
        assert sub_segment.is_article_type

    def test_create_sub_segment_with_all_fields(self):
        """Create sub-segment with all optional fields populated."""
        sub_segment = EpisodeSubSegment(
            segment_id=5,
            sub_segment_order=3,
            sub_segment_type=SubSegmentType.ARTICLE.value,
            script_text="Full article script text here.",
            article_id=42,
            audio_file_path="/output/audio/segment_5_sub_3.mp3",
            audio_duration_seconds=45.5,
            status=SubSegmentStatus.AUDIO_GENERATED.value,
        )

        assert sub_segment.segment_id == 5
        assert sub_segment.sub_segment_order == 3
        assert sub_segment.article_id == 42
        assert sub_segment.audio_file_path == "/output/audio/segment_5_sub_3.mp3"
        assert sub_segment.audio_duration_seconds == 45.5
        assert sub_segment.status == "audio_generated"


class TestSubSegmentTypes:
    """Tests for sub-segment type enumeration."""

    def test_all_valid_sub_segment_types(self):
        """All valid sub-segment types should be accepted."""
        valid_types = [
            SubSegmentType.NEWS_INTRO,
            SubSegmentType.ARTICLE,
            SubSegmentType.ARTICLE_TRANSITION,
            SubSegmentType.NEWS_OUTRO,
        ]

        for stype in valid_types:
            sub_segment = EpisodeSubSegment(
                segment_id=1,
                sub_segment_order=0,
                sub_segment_type=stype.value,
                script_text="Test",
            )
            assert sub_segment.sub_segment_type == stype.value

    def test_news_intro_type(self):
        """News intro sub-segment type."""
        sub_segment = EpisodeSubSegment(
            segment_id=1,
            sub_segment_order=0,
            sub_segment_type=SubSegmentType.NEWS_INTRO.value,
            script_text="Welcome to the news segment.",
        )
        assert sub_segment.sub_segment_type == "news_intro"
        assert not sub_segment.is_article_type

    def test_article_transition_type(self):
        """Article transition sub-segment type."""
        sub_segment = EpisodeSubSegment(
            segment_id=1,
            sub_segment_order=2,
            sub_segment_type=SubSegmentType.ARTICLE_TRANSITION.value,
            script_text="Moving on to our next story.",
        )
        assert sub_segment.sub_segment_type == "article_transition"
        assert not sub_segment.is_article_type

    def test_news_outro_type(self):
        """News outro sub-segment type."""
        sub_segment = EpisodeSubSegment(
            segment_id=1,
            sub_segment_order=5,
            sub_segment_type=SubSegmentType.NEWS_OUTRO.value,
            script_text="That's all for the news today.",
        )
        assert sub_segment.sub_segment_type == "news_outro"
        assert not sub_segment.is_article_type


class TestSubSegmentStatus:
    """Tests for sub-segment status states."""

    def test_all_valid_status_values(self):
        """All valid status values should be accepted."""
        valid_statuses = [
            SubSegmentStatus.PENDING,
            SubSegmentStatus.AUDIO_GENERATING,
            SubSegmentStatus.AUDIO_GENERATED,
            SubSegmentStatus.FAILED,
        ]

        for status in valid_statuses:
            sub_segment = EpisodeSubSegment(
                segment_id=1,
                sub_segment_order=0,
                sub_segment_type="article",
                script_text="Test",
                status=status.value,
            )
            assert sub_segment.status == status.value

    def test_default_status_is_pending(self):
        """Default status should be pending (SQLAlchemy default applies on DB insert)."""
        # Note: SQLAlchemy Column default only applies during flush/insert,
        # not when creating an object in memory. For unit tests without DB,
        # we verify the expected default value constant.
        assert SubSegmentStatus.PENDING.value == "pending"

        # Verify model accepts pending status
        sub_segment = EpisodeSubSegment(
            segment_id=1,
            sub_segment_order=0,
            sub_segment_type="article",
            script_text="Test",
            status=SubSegmentStatus.PENDING.value,
        )
        assert sub_segment.status == SubSegmentStatus.PENDING.value


class TestSubSegmentStateTransitions:
    """Tests for sub-segment status transitions."""

    def test_mark_as_generating(self):
        """Transition to audio_generating status."""
        sub_segment = EpisodeSubSegment(
            segment_id=1,
            sub_segment_order=0,
            sub_segment_type="article",
            script_text="Test",
            status=SubSegmentStatus.PENDING.value,
        )
        assert sub_segment.status == "pending"

        sub_segment.mark_as_generating()

        assert sub_segment.status == SubSegmentStatus.AUDIO_GENERATING.value

    def test_mark_as_completed(self):
        """Transition to audio_generated status with audio metadata."""
        sub_segment = EpisodeSubSegment(
            segment_id=1,
            sub_segment_order=0,
            sub_segment_type="article",
            script_text="Test",
            status=SubSegmentStatus.AUDIO_GENERATING.value,
        )

        sub_segment.mark_as_completed(
            audio_file_path="/output/audio/test.mp3",
            audio_duration_seconds=30.5,
        )

        assert sub_segment.status == SubSegmentStatus.AUDIO_GENERATED.value
        assert sub_segment.audio_file_path == "/output/audio/test.mp3"
        assert sub_segment.audio_duration_seconds == 30.5
        assert sub_segment.error_message is None

    def test_mark_as_failed(self):
        """Transition to failed status with error message."""
        sub_segment = EpisodeSubSegment(
            segment_id=1,
            sub_segment_order=0,
            sub_segment_type="article",
            script_text="Test",
            status=SubSegmentStatus.AUDIO_GENERATING.value,
        )

        sub_segment.mark_as_failed("TTS generation failed: voice not found")

        assert sub_segment.status == SubSegmentStatus.FAILED.value
        assert sub_segment.error_message == "TTS generation failed: voice not found"


class TestSubSegmentIsTerminal:
    """Tests for is_terminal property."""

    def test_pending_is_not_terminal(self):
        """Pending status should not be terminal."""
        sub_segment = EpisodeSubSegment(
            segment_id=1,
            sub_segment_order=0,
            sub_segment_type="article",
            script_text="Test",
            status=SubSegmentStatus.PENDING.value,
        )
        assert not sub_segment.is_terminal

    def test_audio_generating_is_not_terminal(self):
        """Audio generating status should not be terminal."""
        sub_segment = EpisodeSubSegment(
            segment_id=1,
            sub_segment_order=0,
            sub_segment_type="article",
            script_text="Test",
            status=SubSegmentStatus.AUDIO_GENERATING.value,
        )
        assert not sub_segment.is_terminal

    def test_audio_generated_is_terminal(self):
        """Audio generated status should be terminal."""
        sub_segment = EpisodeSubSegment(
            segment_id=1,
            sub_segment_order=0,
            sub_segment_type="article",
            script_text="Test",
            status=SubSegmentStatus.AUDIO_GENERATED.value,
        )
        assert sub_segment.is_terminal

    def test_failed_is_terminal(self):
        """Failed status should be terminal."""
        sub_segment = EpisodeSubSegment(
            segment_id=1,
            sub_segment_order=0,
            sub_segment_type="article",
            script_text="Test",
            status=SubSegmentStatus.FAILED.value,
        )
        assert sub_segment.is_terminal


class TestSubSegmentRepr:
    """Tests for __repr__ method."""

    def test_repr_format(self):
        """Test string representation format."""
        sub_segment = EpisodeSubSegment(
            segment_id=5,
            sub_segment_order=2,
            sub_segment_type="article",
            script_text="Test",
            status="pending",
        )
        # Set sub_segment_id manually for testing repr
        sub_segment.sub_segment_id = 10

        repr_str = repr(sub_segment)

        assert "EpisodeSubSegment" in repr_str
        assert "id=10" in repr_str
        assert "segment_id=5" in repr_str
        assert "type=article" in repr_str
        assert "order=2" in repr_str
        assert "status=pending" in repr_str
