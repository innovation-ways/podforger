"""Unit tests for Podcast.get_calculated_duration_minutes().

Tests the segment_mix duration calculation logic that handles:
- Format A (Database/API): {"segments": {"intro": {"included": true, "targetMinutes": 2}, ...}}
- Format B (Frontend): {"segments": {"introSegment": {"enabled": true, "targetDuration": 2}, ...}}
- Fallback to target_duration_minutes when segment_mix is invalid/missing

This is critical for quota checks - ensures users are charged for actual configured duration,
not stale target_duration_minutes values.
"""

import pytest
from app.models.podcast import Podcast


class TestGetCalculatedDurationMinutes:
    """Tests for Podcast.get_calculated_duration_minutes() method."""

    # ==========================================================================
    # Format A (Database/API format) Tests
    # ==========================================================================

    def test_format_a_all_segments_enabled(self):
        """Test Format A with all segments enabled."""
        podcast = Podcast(
            user_id=1,
            title="Test",
            language_code="en",
            target_duration_minutes=30,  # Should be ignored
            segment_mix={
                "segments": {
                    "intro": {"included": True, "targetMinutes": 2},
                    "news": {"included": True, "targetMinutes": 10},
                    "topics": {"included": True, "targetMinutes": 15},
                    "outro": {"included": True, "targetMinutes": 1},
                }
            }
        )
        # 2 + 10 + 15 + 1 = 28
        assert podcast.get_calculated_duration_minutes() == 28

    def test_format_a_topics_only(self):
        """Test Format A with only topics enabled (podcast_id=13 scenario)."""
        podcast = Podcast(
            user_id=1,
            title="Test short podcast",
            language_code="en",
            target_duration_minutes=20,  # Stale value - should be ignored
            segment_mix={
                "segments": {
                    "intro": {"included": False, "targetMinutes": 0.5},
                    "news": {"included": False, "targetMinutes": 0},
                    "topics": {"included": True, "targetMinutes": 4},
                    "outro": {"included": False, "targetMinutes": 0},
                }
            }
        )
        # Only topics enabled: 4 minutes
        assert podcast.get_calculated_duration_minutes() == 4

    def test_format_a_partial_segments(self):
        """Test Format A with some segments enabled."""
        podcast = Podcast(
            user_id=1,
            title="Test",
            language_code="en",
            target_duration_minutes=30,
            segment_mix={
                "segments": {
                    "intro": {"included": True, "targetMinutes": 1},
                    "news": {"included": False, "targetMinutes": 10},
                    "topics": {"included": True, "targetMinutes": 8},
                    "outro": {"included": True, "targetMinutes": 0.5},
                }
            }
        )
        # 1 + 8 + 0.5 = 9.5 -> ceil = 10
        assert podcast.get_calculated_duration_minutes() == 10

    def test_format_a_fractional_minutes_rounds_up(self):
        """Test that fractional minutes are rounded up."""
        podcast = Podcast(
            user_id=1,
            title="Test",
            language_code="en",
            target_duration_minutes=20,
            segment_mix={
                "segments": {
                    "intro": {"included": True, "targetMinutes": 0.5},
                    "news": {"included": False, "targetMinutes": 0},
                    "topics": {"included": True, "targetMinutes": 4},
                    "outro": {"included": False, "targetMinutes": 0},
                }
            }
        )
        # 0.5 + 4 = 4.5 -> ceil = 5
        assert podcast.get_calculated_duration_minutes() == 5

    # ==========================================================================
    # Format B (Frontend format) Tests
    # ==========================================================================

    def test_format_b_all_segments_enabled(self):
        """Test Format B with all segments enabled."""
        podcast = Podcast(
            user_id=1,
            title="Test",
            language_code="en",
            target_duration_minutes=30,
            segment_mix={
                "segments": {
                    "introSegment": {"enabled": True, "targetDuration": 2},
                    "newsSegment": {"enabled": True, "targetDuration": 10},
                    "topicSegments": [
                        {"enabled": True, "targetDuration": 5},
                        {"enabled": True, "targetDuration": 5},
                        {"enabled": True, "targetDuration": 5},
                    ],
                    "outroSegment": {"enabled": True, "targetDuration": 1},
                }
            }
        )
        # 2 + 10 + 5 + 5 + 5 + 1 = 28
        assert podcast.get_calculated_duration_minutes() == 28

    def test_format_b_topics_only(self):
        """Test Format B with only topics enabled."""
        podcast = Podcast(
            user_id=1,
            title="Test",
            language_code="en",
            target_duration_minutes=20,
            segment_mix={
                "segments": {
                    "introSegment": {"enabled": False, "targetDuration": 2},
                    "newsSegment": {"enabled": False, "targetDuration": 10},
                    "topicSegments": [
                        {"enabled": True, "targetDuration": 4},
                    ],
                    "outroSegment": {"enabled": False, "targetDuration": 1},
                }
            }
        )
        assert podcast.get_calculated_duration_minutes() == 4

    def test_format_b_partial_topic_segments(self):
        """Test Format B with some topic segments disabled."""
        podcast = Podcast(
            user_id=1,
            title="Test",
            language_code="en",
            target_duration_minutes=30,
            segment_mix={
                "segments": {
                    "introSegment": {"enabled": True, "targetDuration": 1},
                    "newsSegment": {"enabled": False, "targetDuration": 10},
                    "topicSegments": [
                        {"enabled": True, "targetDuration": 5},
                        {"enabled": False, "targetDuration": 5},  # Disabled
                        {"enabled": True, "targetDuration": 3},
                    ],
                    "outroSegment": {"enabled": True, "targetDuration": 1},
                }
            }
        )
        # 1 + 5 + 3 + 1 = 10
        assert podcast.get_calculated_duration_minutes() == 10

    # ==========================================================================
    # Fallback Tests
    # ==========================================================================

    def test_no_segment_mix_falls_back_to_target_duration(self):
        """Test fallback to target_duration_minutes when segment_mix is None."""
        podcast = Podcast(
            user_id=1,
            title="Test",
            language_code="en",
            target_duration_minutes=15,
            segment_mix=None
        )
        assert podcast.get_calculated_duration_minutes() == 15

    def test_empty_segment_mix_falls_back_to_target_duration(self):
        """Test fallback when segment_mix is empty dict."""
        podcast = Podcast(
            user_id=1,
            title="Test",
            language_code="en",
            target_duration_minutes=25,
            segment_mix={}
        )
        assert podcast.get_calculated_duration_minutes() == 25

    def test_no_segments_key_falls_back_to_target_duration(self):
        """Test fallback when segment_mix has no 'segments' key."""
        podcast = Podcast(
            user_id=1,
            title="Test",
            language_code="en",
            target_duration_minutes=20,
            segment_mix={"totalDurationMinutes": 30}  # No 'segments' key
        )
        assert podcast.get_calculated_duration_minutes() == 20

    def test_all_segments_disabled_falls_back_to_target_duration(self):
        """Test fallback when all segments are disabled."""
        podcast = Podcast(
            user_id=1,
            title="Test",
            language_code="en",
            target_duration_minutes=20,
            segment_mix={
                "segments": {
                    "intro": {"included": False, "targetMinutes": 2},
                    "news": {"included": False, "targetMinutes": 10},
                    "topics": {"included": False, "targetMinutes": 15},
                    "outro": {"included": False, "targetMinutes": 1},
                }
            }
        )
        # All disabled, should fall back to target_duration_minutes
        assert podcast.get_calculated_duration_minutes() == 20

    def test_no_target_duration_and_no_segment_mix_defaults_to_20(self):
        """Test default of 20 minutes when both values are missing."""
        podcast = Podcast(
            user_id=1,
            title="Test",
            language_code="en",
            target_duration_minutes=None,
            segment_mix=None
        )
        assert podcast.get_calculated_duration_minutes() == 20

    # ==========================================================================
    # Edge Cases
    # ==========================================================================

    def test_format_a_with_zero_duration_segments(self):
        """Test Format A with some segments having 0 duration."""
        podcast = Podcast(
            user_id=1,
            title="Test",
            language_code="en",
            target_duration_minutes=20,
            segment_mix={
                "segments": {
                    "intro": {"included": True, "targetMinutes": 0},  # Zero duration
                    "news": {"included": True, "targetMinutes": 5},
                    "topics": {"included": True, "targetMinutes": 10},
                    "outro": {"included": True, "targetMinutes": 0},  # Zero duration
                }
            }
        )
        # 0 + 5 + 10 + 0 = 15
        assert podcast.get_calculated_duration_minutes() == 15

    def test_format_b_empty_topic_segments_array(self):
        """Test Format B with empty topicSegments array."""
        podcast = Podcast(
            user_id=1,
            title="Test",
            language_code="en",
            target_duration_minutes=20,
            segment_mix={
                "segments": {
                    "introSegment": {"enabled": True, "targetDuration": 2},
                    "newsSegment": {"enabled": True, "targetDuration": 10},
                    "topicSegments": [],  # Empty array
                    "outroSegment": {"enabled": True, "targetDuration": 1},
                }
            }
        )
        # 2 + 10 + 1 = 13
        assert podcast.get_calculated_duration_minutes() == 13

    def test_mixed_format_detection_prefers_format_a(self):
        """Test that Format A keys take precedence when both formats present."""
        podcast = Podcast(
            user_id=1,
            title="Test",
            language_code="en",
            target_duration_minutes=30,
            segment_mix={
                "segments": {
                    # Format A keys
                    "intro": {"included": True, "targetMinutes": 2},
                    "topics": {"included": True, "targetMinutes": 5},
                    # Format B keys (should be ignored)
                    "introSegment": {"enabled": True, "targetDuration": 10},
                }
            }
        )
        # Should use Format A: 2 + 5 = 7
        assert podcast.get_calculated_duration_minutes() == 7
