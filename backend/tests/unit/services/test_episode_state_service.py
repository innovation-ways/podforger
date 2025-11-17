"""
Unit tests for Episode State Service.

Tests episode state machine validation, transitions, and state classifications.
Follows TDD principles with comprehensive edge case coverage.
"""

import pytest
from app.services.episode_state_service import EpisodeStateService


class TestEpisodeStateServiceValidateTransition:
    """Test suite for validate_transition method."""

    # Valid Transitions Tests

    def test_validate_transition_pending_to_generating_content(self):
        """Test valid transition from pending to generating_content."""
        # Should not raise exception
        EpisodeStateService.validate_transition("pending", "generating_content")

    def test_validate_transition_pending_to_failed(self):
        """Test valid transition from pending to failed."""
        EpisodeStateService.validate_transition("pending", "failed")

    def test_validate_transition_pending_to_cancelled(self):
        """Test valid transition from pending to cancelled."""
        EpisodeStateService.validate_transition("pending", "cancelled")

    def test_validate_transition_pending_allows_skip_to_any_state(self):
        """Test pending allows admin to skip to any state (manual override)."""
        skip_states = [
            "generating_topics",
            "writing_script",
            "generating_audio",
            "processing_audio",
            "concatenating_audio",
            "completed",
        ]
        for state in skip_states:
            EpisodeStateService.validate_transition("pending", state)

    def test_validate_transition_generating_content_to_generating_topics(self):
        """Test valid transition from generating_content to generating_topics."""
        EpisodeStateService.validate_transition("generating_content", "generating_topics")

    def test_validate_transition_generating_topics_to_writing_script(self):
        """Test valid transition from generating_topics to writing_script."""
        EpisodeStateService.validate_transition("generating_topics", "writing_script")

    def test_validate_transition_writing_script_to_generating_audio(self):
        """Test valid transition from writing_script to generating_audio."""
        EpisodeStateService.validate_transition("writing_script", "generating_audio")

    def test_validate_transition_generating_audio_to_processing_audio(self):
        """Test valid transition from generating_audio to processing_audio."""
        EpisodeStateService.validate_transition("generating_audio", "processing_audio")

    def test_validate_transition_processing_audio_to_concatenating_audio(self):
        """Test valid transition from processing_audio to concatenating_audio."""
        EpisodeStateService.validate_transition("processing_audio", "concatenating_audio")

    def test_validate_transition_concatenating_audio_to_completed(self):
        """Test valid transition from concatenating_audio to completed."""
        EpisodeStateService.validate_transition("concatenating_audio", "completed")

    def test_validate_transition_completed_to_archived(self):
        """Test valid transition from completed to archived."""
        EpisodeStateService.validate_transition("completed", "archived")

    def test_validate_transition_failed_to_pending_retry(self):
        """Test valid retry transition from failed to pending."""
        EpisodeStateService.validate_transition("failed", "pending")

    def test_validate_transition_any_processing_state_to_failed(self):
        """Test all processing states can transition to failed."""
        processing_states = [
            "generating_content",
            "generating_topics",
            "writing_script",
            "generating_audio",
            "processing_audio",
            "concatenating_audio",
        ]
        for state in processing_states:
            EpisodeStateService.validate_transition(state, "failed")

    def test_validate_transition_any_processing_state_to_cancelled(self):
        """Test all processing states can transition to cancelled."""
        processing_states = [
            "generating_content",
            "generating_topics",
            "writing_script",
            "generating_audio",
            "processing_audio",
            "concatenating_audio",
        ]
        for state in processing_states:
            EpisodeStateService.validate_transition(state, "cancelled")

    # Invalid Transitions Tests

    def test_validate_transition_invalid_current_state_raises_error(self):
        """Test invalid current state raises ValueError."""
        with pytest.raises(ValueError) as exc_info:
            EpisodeStateService.validate_transition("invalid_state", "pending")

        assert "Invalid current state: invalid_state" in str(exc_info.value)

    def test_validate_transition_invalid_target_state_raises_error(self):
        """Test invalid target state raises ValueError."""
        with pytest.raises(ValueError) as exc_info:
            EpisodeStateService.validate_transition("pending", "invalid_state")

        assert "Invalid target state: invalid_state" in str(exc_info.value)

    def test_validate_transition_backwards_not_allowed(self):
        """Test backwards transitions are not allowed (except failed retry)."""
        invalid_backwards = [
            ("generating_content", "pending"),
            ("generating_topics", "generating_content"),
            ("writing_script", "generating_topics"),
            ("generating_audio", "writing_script"),
            ("processing_audio", "generating_audio"),
            ("concatenating_audio", "processing_audio"),
            ("completed", "concatenating_audio"),
        ]
        for current, target in invalid_backwards:
            with pytest.raises(ValueError) as exc_info:
                EpisodeStateService.validate_transition(current, target)

            assert f"Invalid transition from '{current}' to '{target}'" in str(exc_info.value)

    def test_validate_transition_skipping_states_not_allowed_except_pending(self):
        """Test skipping states not allowed (except from pending)."""
        # generating_content cannot skip to writing_script
        with pytest.raises(ValueError) as exc_info:
            EpisodeStateService.validate_transition("generating_content", "writing_script")

        assert "Invalid transition from 'generating_content' to 'writing_script'" in str(exc_info.value)

    def test_validate_transition_terminal_state_cancelled_no_transitions(self):
        """Test cancelled terminal state allows no transitions."""
        target_states = [
            "pending",
            "generating_content",
            "generating_topics",
            "writing_script",
            "generating_audio",
            "processing_audio",
            "concatenating_audio",
            "completed",
            "failed",
            "archived",
        ]
        for target in target_states:
            with pytest.raises(ValueError) as exc_info:
                EpisodeStateService.validate_transition("cancelled", target)

            error_msg = str(exc_info.value)
            assert f"Invalid transition from 'cancelled' to '{target}'" in error_msg
            assert "Allowed transitions: none" in error_msg

    def test_validate_transition_terminal_state_archived_no_transitions(self):
        """Test archived terminal state allows no transitions."""
        target_states = [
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
        ]
        for target in target_states:
            with pytest.raises(ValueError) as exc_info:
                EpisodeStateService.validate_transition("archived", target)

            error_msg = str(exc_info.value)
            assert f"Invalid transition from 'archived' to '{target}'" in error_msg
            assert "Allowed transitions: none" in error_msg

    def test_validate_transition_completed_only_to_archived(self):
        """Test completed state can only transition to archived."""
        invalid_targets = [
            "pending",
            "generating_content",
            "generating_topics",
            "writing_script",
            "generating_audio",
            "processing_audio",
            "concatenating_audio",
            "failed",
            "cancelled",
        ]
        for target in invalid_targets:
            with pytest.raises(ValueError):
                EpisodeStateService.validate_transition("completed", target)

    def test_validate_transition_failed_only_to_pending(self):
        """Test failed state can only transition to pending (retry)."""
        invalid_targets = [
            "generating_content",
            "generating_topics",
            "writing_script",
            "generating_audio",
            "processing_audio",
            "concatenating_audio",
            "completed",
            "cancelled",
            "archived",
        ]
        for target in invalid_targets:
            with pytest.raises(ValueError):
                EpisodeStateService.validate_transition("failed", target)

    def test_validate_transition_error_message_includes_allowed_transitions(self):
        """Test error message includes list of allowed transitions."""
        with pytest.raises(ValueError) as exc_info:
            EpisodeStateService.validate_transition("generating_content", "completed")

        error_msg = str(exc_info.value)
        assert "Allowed transitions:" in error_msg
        assert "generating_topics" in error_msg
        assert "failed" in error_msg
        assert "cancelled" in error_msg


class TestEpisodeStateServiceTerminalStates:
    """Test suite for is_terminal_state method."""

    def test_is_terminal_state_cancelled_returns_true(self):
        """Test cancelled is identified as terminal state."""
        assert EpisodeStateService.is_terminal_state("cancelled") is True

    def test_is_terminal_state_archived_returns_true(self):
        """Test archived is identified as terminal state."""
        assert EpisodeStateService.is_terminal_state("archived") is True

    def test_is_terminal_state_all_terminal_states(self):
        """Test all terminal states return True."""
        terminal_states = ["cancelled", "archived"]
        for state in terminal_states:
            assert EpisodeStateService.is_terminal_state(state) is True

    def test_is_terminal_state_non_terminal_states_return_false(self):
        """Test non-terminal states return False."""
        non_terminal = [
            "pending",
            "generating_content",
            "generating_topics",
            "writing_script",
            "generating_audio",
            "processing_audio",
            "concatenating_audio",
            "completed",
            "failed",
        ]
        for state in non_terminal:
            assert EpisodeStateService.is_terminal_state(state) is False

    def test_is_terminal_state_completed_is_not_terminal(self):
        """Test completed is NOT terminal (can transition to archived)."""
        assert EpisodeStateService.is_terminal_state("completed") is False

    def test_is_terminal_state_failed_is_not_terminal(self):
        """Test failed is NOT terminal (can retry to pending)."""
        assert EpisodeStateService.is_terminal_state("failed") is False

    def test_is_terminal_state_invalid_state_returns_false(self):
        """Test invalid state returns False (not in TERMINAL_STATES set)."""
        assert EpisodeStateService.is_terminal_state("invalid_state") is False


class TestEpisodeStateServiceBulkSafeStates:
    """Test suite for is_bulk_safe_state method."""

    def test_is_bulk_safe_state_cancelled_returns_true(self):
        """Test cancelled is bulk-safe."""
        assert EpisodeStateService.is_bulk_safe_state("cancelled") is True

    def test_is_bulk_safe_state_archived_returns_true(self):
        """Test archived is bulk-safe."""
        assert EpisodeStateService.is_bulk_safe_state("archived") is True

    def test_is_bulk_safe_state_pending_returns_true(self):
        """Test pending is bulk-safe."""
        assert EpisodeStateService.is_bulk_safe_state("pending") is True

    def test_is_bulk_safe_state_failed_returns_true(self):
        """Test failed is bulk-safe."""
        assert EpisodeStateService.is_bulk_safe_state("failed") is True

    def test_is_bulk_safe_state_all_bulk_safe_states(self):
        """Test all bulk-safe states return True."""
        bulk_safe = ["cancelled", "archived", "pending", "failed"]
        for state in bulk_safe:
            assert EpisodeStateService.is_bulk_safe_state(state) is True

    def test_is_bulk_safe_state_processing_states_return_false(self):
        """Test processing states are not bulk-safe."""
        not_bulk_safe = [
            "generating_content",
            "generating_topics",
            "writing_script",
            "generating_audio",
            "processing_audio",
            "concatenating_audio",
        ]
        for state in not_bulk_safe:
            assert EpisodeStateService.is_bulk_safe_state(state) is False

    def test_is_bulk_safe_state_completed_returns_false(self):
        """Test completed is not bulk-safe."""
        assert EpisodeStateService.is_bulk_safe_state("completed") is False

    def test_is_bulk_safe_state_invalid_state_returns_false(self):
        """Test invalid state returns False."""
        assert EpisodeStateService.is_bulk_safe_state("invalid_state") is False


class TestEpisodeStateServiceGetNextStates:
    """Test suite for get_next_states method."""

    def test_get_next_states_pending_returns_all_allowed(self):
        """Test pending returns all admin-override states."""
        next_states = EpisodeStateService.get_next_states("pending")

        expected = [
            "generating_content",
            "generating_topics",
            "writing_script",
            "generating_audio",
            "processing_audio",
            "concatenating_audio",
            "completed",
            "failed",
            "cancelled",
        ]
        assert set(next_states) == set(expected)

    def test_get_next_states_generating_content(self):
        """Test get_next_states for generating_content."""
        next_states = EpisodeStateService.get_next_states("generating_content")
        assert set(next_states) == {"generating_topics", "failed", "cancelled"}

    def test_get_next_states_generating_topics(self):
        """Test get_next_states for generating_topics."""
        next_states = EpisodeStateService.get_next_states("generating_topics")
        assert set(next_states) == {"writing_script", "failed", "cancelled"}

    def test_get_next_states_writing_script(self):
        """Test get_next_states for writing_script."""
        next_states = EpisodeStateService.get_next_states("writing_script")
        assert set(next_states) == {"generating_audio", "failed", "cancelled"}

    def test_get_next_states_generating_audio(self):
        """Test get_next_states for generating_audio."""
        next_states = EpisodeStateService.get_next_states("generating_audio")
        assert set(next_states) == {"processing_audio", "failed", "cancelled"}

    def test_get_next_states_processing_audio(self):
        """Test get_next_states for processing_audio."""
        next_states = EpisodeStateService.get_next_states("processing_audio")
        assert set(next_states) == {"concatenating_audio", "failed", "cancelled"}

    def test_get_next_states_concatenating_audio(self):
        """Test get_next_states for concatenating_audio."""
        next_states = EpisodeStateService.get_next_states("concatenating_audio")
        assert set(next_states) == {"completed", "failed", "cancelled"}

    def test_get_next_states_completed(self):
        """Test get_next_states for completed."""
        next_states = EpisodeStateService.get_next_states("completed")
        assert next_states == ["archived"]

    def test_get_next_states_failed(self):
        """Test get_next_states for failed (retry only)."""
        next_states = EpisodeStateService.get_next_states("failed")
        assert next_states == ["pending"]

    def test_get_next_states_cancelled_returns_empty(self):
        """Test terminal state cancelled returns empty list."""
        next_states = EpisodeStateService.get_next_states("cancelled")
        assert next_states == []

    def test_get_next_states_archived_returns_empty(self):
        """Test terminal state archived returns empty list."""
        next_states = EpisodeStateService.get_next_states("archived")
        assert next_states == []

    def test_get_next_states_invalid_state_raises_error(self):
        """Test invalid state raises ValueError."""
        with pytest.raises(ValueError) as exc_info:
            EpisodeStateService.get_next_states("invalid_state")

        assert "Invalid state: invalid_state" in str(exc_info.value)

    def test_get_next_states_all_valid_states(self):
        """Test get_next_states works for all valid states."""
        all_states = [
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
        for state in all_states:
            # Should not raise exception
            next_states = EpisodeStateService.get_next_states(state)
            assert isinstance(next_states, list)


class TestEpisodeStateServiceRetryable:
    """Test suite for is_retryable method."""

    def test_is_retryable_failed_returns_true(self):
        """Test failed state is retryable."""
        assert EpisodeStateService.is_retryable("failed") is True

    def test_is_retryable_non_failed_states_return_false(self):
        """Test all non-failed states are not retryable."""
        non_retryable = [
            "pending",
            "generating_content",
            "generating_topics",
            "writing_script",
            "generating_audio",
            "processing_audio",
            "concatenating_audio",
            "completed",
            "cancelled",
            "archived",
        ]
        for state in non_retryable:
            assert EpisodeStateService.is_retryable(state) is False

    def test_is_retryable_invalid_state_returns_false(self):
        """Test invalid state returns False."""
        assert EpisodeStateService.is_retryable("invalid_state") is False


class TestEpisodeStateServiceStateMachineConstants:
    """Test suite for state machine constants and configuration."""

    def test_all_states_in_valid_states_set(self):
        """Test all states are properly defined in VALID_STATES."""
        expected_states = {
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
        }
        assert EpisodeStateService.VALID_STATES == expected_states

    def test_terminal_states_subset_of_valid_states(self):
        """Test TERMINAL_STATES is subset of VALID_STATES."""
        assert EpisodeStateService.TERMINAL_STATES.issubset(
            EpisodeStateService.VALID_STATES
        )

    def test_bulk_safe_states_subset_of_valid_states(self):
        """Test BULK_SAFE_STATES is subset of VALID_STATES."""
        assert EpisodeStateService.BULK_SAFE_STATES.issubset(
            EpisodeStateService.VALID_STATES
        )

    def test_all_transition_keys_are_valid_states(self):
        """Test all keys in VALID_TRANSITIONS are valid states."""
        for state in EpisodeStateService.VALID_TRANSITIONS.keys():
            assert state in EpisodeStateService.VALID_STATES

    def test_all_transition_values_are_valid_states(self):
        """Test all transition targets are valid states."""
        for transitions in EpisodeStateService.VALID_TRANSITIONS.values():
            for target_state in transitions:
                assert target_state in EpisodeStateService.VALID_STATES

    def test_terminal_states_have_no_outgoing_transitions(self):
        """Test terminal states have empty transition lists."""
        for terminal_state in EpisodeStateService.TERMINAL_STATES:
            transitions = EpisodeStateService.VALID_TRANSITIONS.get(terminal_state, [])
            assert transitions == [], f"{terminal_state} should have no transitions"

    def test_non_terminal_states_have_at_least_one_transition(self):
        """Test non-terminal states have at least one valid transition."""
        non_terminal = EpisodeStateService.VALID_STATES - EpisodeStateService.TERMINAL_STATES
        for state in non_terminal:
            transitions = EpisodeStateService.VALID_TRANSITIONS.get(state, [])
            assert len(transitions) > 0, f"{state} should have at least one transition"


class TestEpisodeStateServiceCompleteWorkflows:
    """Test suite for complete episode workflows."""

    def test_complete_happy_path_workflow(self):
        """Test complete episode generation workflow (happy path)."""
        workflow = [
            ("pending", "generating_content"),
            ("generating_content", "generating_topics"),
            ("generating_topics", "writing_script"),
            ("writing_script", "generating_audio"),
            ("generating_audio", "processing_audio"),
            ("processing_audio", "concatenating_audio"),
            ("concatenating_audio", "completed"),
            ("completed", "archived"),
        ]

        for current, next_state in workflow:
            # Should not raise exception
            EpisodeStateService.validate_transition(current, next_state)

    def test_workflow_with_failure_and_retry(self):
        """Test workflow with failure and retry."""
        workflow = [
            ("pending", "generating_content"),
            ("generating_content", "generating_topics"),
            ("generating_topics", "failed"),  # Failure occurs
            ("failed", "pending"),  # Retry
            ("pending", "generating_content"),  # Resume
            ("generating_content", "generating_topics"),
            ("generating_topics", "writing_script"),
            ("writing_script", "generating_audio"),
            ("generating_audio", "processing_audio"),
            ("processing_audio", "concatenating_audio"),
            ("concatenating_audio", "completed"),
        ]

        for current, next_state in workflow:
            EpisodeStateService.validate_transition(current, next_state)

    def test_workflow_with_cancellation(self):
        """Test workflow with cancellation at various stages."""
        cancellation_points = [
            ("pending", "cancelled"),
            ("generating_content", "cancelled"),
            ("generating_topics", "cancelled"),
            ("writing_script", "cancelled"),
            ("generating_audio", "cancelled"),
            ("processing_audio", "cancelled"),
            ("concatenating_audio", "cancelled"),
        ]

        for current, next_state in cancellation_points:
            EpisodeStateService.validate_transition(current, next_state)

    def test_admin_override_skip_to_completed(self):
        """Test admin can skip from pending directly to completed."""
        # Admin override from pending
        EpisodeStateService.validate_transition("pending", "completed")
        # Then archive
        EpisodeStateService.validate_transition("completed", "archived")

    def test_all_processing_states_can_fail_then_retry(self):
        """Test all processing states can fail and retry."""
        processing_states = [
            "generating_content",
            "generating_topics",
            "writing_script",
            "generating_audio",
            "processing_audio",
            "concatenating_audio",
        ]

        for state in processing_states:
            # Transition to failed
            EpisodeStateService.validate_transition(state, "failed")
            # Retry from failed
            EpisodeStateService.validate_transition("failed", "pending")
