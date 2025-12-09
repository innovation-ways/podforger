"""
Integration tests for EpisodeStateService.

Tests state transition validation logic and state machine enforcement.
"""

import pytest

from app.services.episode_state_service import EpisodeStateService

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


class TestValidateTransition:
    """Tests for validate_transition method."""

    def test_valid_transition_pending_to_generating_content(self):
        """Test valid transition from pending to generating_content."""
        EpisodeStateService.validate_transition(
            current_state="pending",
            new_state="generating_content"
        )
        # Should not raise

    def test_valid_transition_generating_content_to_generating_topics(self):
        """Test valid transition generating_content -> generating_topics."""
        EpisodeStateService.validate_transition(
            current_state="generating_content",
            new_state="generating_topics"
        )

    def test_valid_transition_to_failed(self):
        """Test any state can transition to failed."""
        for state in [
            "generating_content", "generating_topics", "writing_script",
            "generating_audio", "processing_audio", "concatenating_audio"
        ]:
            EpisodeStateService.validate_transition(
                current_state=state,
                new_state="failed"
            )

    def test_valid_transition_to_cancelled(self):
        """Test intermediate states can transition to cancelled."""
        for state in [
            "pending", "generating_content", "generating_topics",
            "writing_script", "generating_audio", "processing_audio"
        ]:
            EpisodeStateService.validate_transition(
                current_state=state,
                new_state="cancelled"
            )

    def test_valid_transition_failed_to_pending(self):
        """Test failed can retry to pending."""
        EpisodeStateService.validate_transition(
            current_state="failed",
            new_state="pending"
        )

    def test_valid_transition_completed_to_archived(self):
        """Test completed can transition to archived."""
        EpisodeStateService.validate_transition(
            current_state="completed",
            new_state="archived"
        )

    def test_invalid_transition_backwards(self):
        """Test invalid backward transition."""
        with pytest.raises(ValueError) as exc_info:
            EpisodeStateService.validate_transition(
                current_state="generating_topics",
                new_state="generating_content"
            )

        assert "Invalid transition" in str(exc_info.value)

    def test_invalid_current_state(self):
        """Test with invalid current state."""
        with pytest.raises(ValueError) as exc_info:
            EpisodeStateService.validate_transition(
                current_state="invalid_state",
                new_state="completed"
            )

        assert "Invalid current state" in str(exc_info.value)

    def test_invalid_target_state(self):
        """Test with invalid target state."""
        with pytest.raises(ValueError) as exc_info:
            EpisodeStateService.validate_transition(
                current_state="pending",
                new_state="invalid_state"
            )

        assert "Invalid target state" in str(exc_info.value)

    def test_invalid_transition_from_terminal_state(self):
        """Test transition from terminal state is invalid."""
        # Cancelled is terminal
        with pytest.raises(ValueError) as exc_info:
            EpisodeStateService.validate_transition(
                current_state="cancelled",
                new_state="pending"
            )

        assert "Invalid transition" in str(exc_info.value)

    def test_admin_skip_from_pending(self):
        """Test admin can skip steps from pending."""
        # Admin skip to any processing state
        valid_skips = [
            "generating_topics", "writing_script", "generating_audio",
            "processing_audio", "concatenating_audio", "completed"
        ]

        for target in valid_skips:
            EpisodeStateService.validate_transition(
                current_state="pending",
                new_state=target
            )


class TestIsTerminalState:
    """Tests for is_terminal_state method."""

    def test_cancelled_is_terminal(self):
        """Test cancelled is terminal state."""
        assert EpisodeStateService.is_terminal_state("cancelled") is True

    def test_archived_is_terminal(self):
        """Test archived is terminal state."""
        assert EpisodeStateService.is_terminal_state("archived") is True

    def test_completed_is_not_terminal(self):
        """Test completed is not terminal (can be archived)."""
        assert EpisodeStateService.is_terminal_state("completed") is False

    def test_pending_is_not_terminal(self):
        """Test pending is not terminal."""
        assert EpisodeStateService.is_terminal_state("pending") is False

    def test_failed_is_not_terminal(self):
        """Test failed is not terminal (can retry)."""
        assert EpisodeStateService.is_terminal_state("failed") is False


class TestIsBulkSafeState:
    """Tests for is_bulk_safe_state method."""

    def test_cancelled_is_bulk_safe(self):
        """Test cancelled is safe for bulk operations."""
        assert EpisodeStateService.is_bulk_safe_state("cancelled") is True

    def test_archived_is_bulk_safe(self):
        """Test archived is safe for bulk operations."""
        assert EpisodeStateService.is_bulk_safe_state("archived") is True

    def test_pending_is_bulk_safe(self):
        """Test pending is safe for bulk operations."""
        assert EpisodeStateService.is_bulk_safe_state("pending") is True

    def test_failed_is_bulk_safe(self):
        """Test failed is safe for bulk operations."""
        assert EpisodeStateService.is_bulk_safe_state("failed") is True

    def test_generating_content_not_bulk_safe(self):
        """Test generating_content is not safe for bulk."""
        assert EpisodeStateService.is_bulk_safe_state("generating_content") is False

    def test_completed_not_bulk_safe(self):
        """Test completed is not safe for bulk."""
        assert EpisodeStateService.is_bulk_safe_state("completed") is False


class TestGetNextStates:
    """Tests for get_next_states method."""

    def test_get_next_states_from_pending(self):
        """Test getting next states from pending."""
        next_states = EpisodeStateService.get_next_states("pending")

        assert "generating_content" in next_states
        assert "failed" in next_states
        assert "cancelled" in next_states
        assert "completed" in next_states  # Admin skip

    def test_get_next_states_from_generating_content(self):
        """Test getting next states from generating_content."""
        next_states = EpisodeStateService.get_next_states("generating_content")

        assert "generating_topics" in next_states
        assert "failed" in next_states
        assert "cancelled" in next_states

    def test_get_next_states_from_completed(self):
        """Test getting next states from completed."""
        next_states = EpisodeStateService.get_next_states("completed")

        assert "archived" in next_states
        assert len(next_states) == 1

    def test_get_next_states_from_terminal(self):
        """Test getting next states from terminal state."""
        next_states = EpisodeStateService.get_next_states("cancelled")

        assert next_states == []

    def test_get_next_states_invalid_state(self):
        """Test getting next states from invalid state."""
        with pytest.raises(ValueError) as exc_info:
            EpisodeStateService.get_next_states("invalid_state")

        assert "Invalid state" in str(exc_info.value)


class TestIsRetryable:
    """Tests for is_retryable method."""

    def test_failed_is_retryable(self):
        """Test failed state is retryable."""
        assert EpisodeStateService.is_retryable("failed") is True

    def test_pending_not_retryable(self):
        """Test pending is not retryable."""
        assert EpisodeStateService.is_retryable("pending") is False

    def test_completed_not_retryable(self):
        """Test completed is not retryable."""
        assert EpisodeStateService.is_retryable("completed") is False

    def test_cancelled_not_retryable(self):
        """Test cancelled is not retryable."""
        assert EpisodeStateService.is_retryable("cancelled") is False


class TestValidStates:
    """Tests for VALID_STATES constant."""

    def test_all_expected_states_present(self):
        """Test all expected states are in VALID_STATES."""
        expected_states = {
            "pending", "generating_content", "generating_topics",
            "writing_script", "generating_audio", "processing_audio",
            "concatenating_audio", "completed", "failed", "cancelled", "archived"
        }

        assert EpisodeStateService.VALID_STATES == expected_states

    def test_valid_states_count(self):
        """Test VALID_STATES has expected count."""
        assert len(EpisodeStateService.VALID_STATES) == 11


class TestValidTransitions:
    """Tests for VALID_TRANSITIONS constant."""

    def test_all_states_have_transitions(self):
        """Test all valid states have transition entries."""
        for state in EpisodeStateService.VALID_STATES:
            assert state in EpisodeStateService.VALID_TRANSITIONS

    def test_transitions_contain_only_valid_states(self):
        """Test all transition targets are valid states."""
        for current_state, targets in EpisodeStateService.VALID_TRANSITIONS.items():
            for target in targets:
                assert target in EpisodeStateService.VALID_STATES, \
                    f"Invalid target state: {target}"


class TestStateTransitionFlow:
    """Integration tests for complete state transition flows."""

    def test_complete_happy_path(self):
        """Test complete episode generation flow."""
        states = [
            "pending",
            "generating_content",
            "generating_topics",
            "writing_script",
            "generating_audio",
            "processing_audio",
            "concatenating_audio",
            "completed"
        ]

        for i in range(len(states) - 1):
            current = states[i]
            next_state = states[i + 1]
            EpisodeStateService.validate_transition(current, next_state)

    def test_failure_and_retry_flow(self):
        """Test failure and retry flow."""
        # Start processing
        EpisodeStateService.validate_transition("pending", "generating_content")

        # Fail during processing
        EpisodeStateService.validate_transition("generating_content", "failed")

        # Retry
        EpisodeStateService.validate_transition("failed", "pending")

        # Complete successfully
        EpisodeStateService.validate_transition("pending", "generating_content")
        EpisodeStateService.validate_transition("generating_content", "generating_topics")

    def test_cancellation_flow(self):
        """Test cancellation at different stages."""
        # Cancel from pending
        EpisodeStateService.validate_transition("pending", "cancelled")

        # Cancel from middle of processing
        EpisodeStateService.validate_transition("generating_audio", "cancelled")

    def test_archival_flow(self):
        """Test archival of completed episode."""
        EpisodeStateService.validate_transition("completed", "archived")
