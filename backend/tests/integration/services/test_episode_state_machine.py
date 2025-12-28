"""
Integration tests for EpisodeStateMachine.

Tests state machine with transition validation and history tracking.
"""

import pytest

from app.services.episode_state_machine import (
    EpisodeStateMachine,
    EpisodeStatus,
    InvalidTransitionError,
)

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


class TestEpisodeStatus:
    """Tests for EpisodeStatus enum."""

    def test_pending_value(self):
        """Test PENDING status value."""
        assert EpisodeStatus.PENDING.value == "pending"

    def test_completed_value(self):
        """Test COMPLETED status value."""
        assert EpisodeStatus.COMPLETED.value == "completed"

    def test_failed_value(self):
        """Test FAILED status value."""
        assert EpisodeStatus.FAILED.value == "failed"

    def test_all_statuses_have_string_values(self):
        """Test all statuses have string values."""
        for status in EpisodeStatus:
            assert isinstance(status.value, str)

    def test_status_from_string(self):
        """Test creating status from string value."""
        status = EpisodeStatus("pending")
        assert status == EpisodeStatus.PENDING

    def test_invalid_status_string(self):
        """Test invalid status string raises ValueError."""
        with pytest.raises(ValueError):
            EpisodeStatus("invalid_status")


class TestEpisodeStateMachineInit:
    """Tests for EpisodeStateMachine initialization."""

    def test_init_creates_empty_history(self):
        """Test initialization creates empty transition history."""
        machine = EpisodeStateMachine()

        assert machine.transition_history == []

    def test_transitions_dict_exists(self):
        """Test TRANSITIONS dict is populated."""
        assert len(EpisodeStateMachine.TRANSITIONS) > 0


class TestCanTransition:
    """Tests for can_transition method."""

    def test_valid_transition_pending_to_generating_content(self):
        """Test valid transition from pending."""
        machine = EpisodeStateMachine()

        assert machine.can_transition("pending", "generating_content") is True

    def test_valid_transition_to_failed(self):
        """Test any state can transition to failed."""
        machine = EpisodeStateMachine()

        states = [
            "pending",
            "generating_content",
            "generating_topics",
            "writing_script",
            "generating_audio",
            "processing_audio",
            "concatenating_audio",
        ]

        for state in states:
            assert machine.can_transition(state, "failed") is True

    def test_invalid_transition_backwards(self):
        """Test invalid backward transition."""
        machine = EpisodeStateMachine()

        assert machine.can_transition("generating_topics", "generating_content") is False

    def test_invalid_transition_from_completed(self):
        """Test completed is terminal."""
        machine = EpisodeStateMachine()

        assert machine.can_transition("completed", "pending") is False
        assert machine.can_transition("completed", "failed") is False

    def test_invalid_status_returns_false(self):
        """Test invalid status values return False."""
        machine = EpisodeStateMachine()

        assert machine.can_transition("invalid", "pending") is False
        assert machine.can_transition("pending", "invalid") is False

    def test_transition_through_pipeline(self):
        """Test valid transitions through pipeline."""
        machine = EpisodeStateMachine()

        pipeline = [
            ("pending", "generating_content"),
            ("generating_content", "generating_topics"),
            ("generating_topics", "writing_script"),
            ("writing_script", "generating_audio"),
            ("generating_audio", "processing_audio"),
            ("processing_audio", "concatenating_audio"),
            ("concatenating_audio", "completed"),
        ]

        for current, next_state in pipeline:
            assert machine.can_transition(current, next_state) is True


class TestTransition:
    """Tests for transition method."""

    def test_valid_transition_returns_new_state(self):
        """Test valid transition returns new state."""
        machine = EpisodeStateMachine()

        result = machine.transition("pending", "generating_content")

        assert result == "generating_content"

    def test_transition_adds_to_history(self):
        """Test transition adds state to history."""
        machine = EpisodeStateMachine()

        machine.transition("pending", "generating_content")

        assert "generating_content" in machine.transition_history

    def test_multiple_transitions_build_history(self):
        """Test multiple transitions build history."""
        machine = EpisodeStateMachine()

        machine.transition("pending", "generating_content")
        machine.transition("generating_content", "generating_topics")
        machine.transition("generating_topics", "writing_script")

        assert machine.transition_history == [
            "generating_content",
            "generating_topics",
            "writing_script",
        ]

    def test_invalid_transition_raises_error(self):
        """Test invalid transition raises InvalidTransitionError."""
        machine = EpisodeStateMachine()

        with pytest.raises(InvalidTransitionError) as exc_info:
            machine.transition("completed", "pending")

        assert "Invalid transition" in str(exc_info.value)
        assert "completed" in str(exc_info.value)
        assert "pending" in str(exc_info.value)

    def test_invalid_transition_does_not_add_to_history(self):
        """Test invalid transition doesn't modify history."""
        machine = EpisodeStateMachine()

        machine.transition("pending", "generating_content")

        try:
            machine.transition("generating_content", "pending")
        except InvalidTransitionError:
            pass

        assert machine.transition_history == ["generating_content"]


class TestGetAllowedTransitions:
    """Tests for get_allowed_transitions method."""

    def test_get_allowed_from_pending(self):
        """Test getting allowed transitions from pending."""
        machine = EpisodeStateMachine()

        allowed = machine.get_allowed_transitions("pending")

        assert "generating_content" in allowed
        assert "failed" in allowed

    def test_get_allowed_from_completed(self):
        """Test completed has no allowed transitions."""
        machine = EpisodeStateMachine()

        allowed = machine.get_allowed_transitions("completed")

        assert allowed == []

    def test_get_allowed_from_invalid_state(self):
        """Test invalid state returns empty list."""
        machine = EpisodeStateMachine()

        allowed = machine.get_allowed_transitions("invalid_state")

        assert allowed == []

    def test_allowed_returns_string_values(self):
        """Test allowed transitions returns string values."""
        machine = EpisodeStateMachine()

        allowed = machine.get_allowed_transitions("pending")

        for transition in allowed:
            assert isinstance(transition, str)


class TestIsTerminalState:
    """Tests for is_terminal_state method."""

    def test_completed_is_terminal(self):
        """Test completed is terminal state."""
        machine = EpisodeStateMachine()

        assert machine.is_terminal_state("completed") is True

    def test_failed_is_terminal(self):
        """Test failed is terminal state."""
        machine = EpisodeStateMachine()

        assert machine.is_terminal_state("failed") is True

    def test_pending_not_terminal(self):
        """Test pending is not terminal."""
        machine = EpisodeStateMachine()

        assert machine.is_terminal_state("pending") is False

    def test_intermediate_states_not_terminal(self):
        """Test intermediate states are not terminal."""
        machine = EpisodeStateMachine()

        intermediate = [
            "generating_content",
            "generating_topics",
            "writing_script",
            "generating_audio",
            "processing_audio",
            "concatenating_audio",
        ]

        for state in intermediate:
            assert machine.is_terminal_state(state) is False


class TestTransitionsConstant:
    """Tests for TRANSITIONS constant."""

    def test_all_episode_statuses_have_transitions(self):
        """Test all EpisodeStatus values have transition entries."""
        for status in EpisodeStatus:
            assert status in EpisodeStateMachine.TRANSITIONS

    def test_transition_targets_are_episode_status(self):
        """Test all transition targets are EpisodeStatus values."""
        for current, targets in EpisodeStateMachine.TRANSITIONS.items():
            assert isinstance(current, EpisodeStatus)
            for target in targets:
                assert isinstance(target, EpisodeStatus)

    def test_terminal_states_have_empty_transitions(self):
        """Test terminal states have empty transition sets."""
        assert EpisodeStateMachine.TRANSITIONS[EpisodeStatus.COMPLETED] == set()
        assert EpisodeStateMachine.TRANSITIONS[EpisodeStatus.FAILED] == set()


class TestStateMachineWorkflows:
    """Integration tests for complete state machine workflows."""

    def test_complete_successful_pipeline(self):
        """Test complete successful episode generation pipeline."""
        machine = EpisodeStateMachine()

        pipeline = [
            ("pending", "generating_content"),
            ("generating_content", "generating_topics"),
            ("generating_topics", "writing_script"),
            ("writing_script", "generating_audio"),
            ("generating_audio", "processing_audio"),
            ("processing_audio", "concatenating_audio"),
            ("concatenating_audio", "completed"),
        ]

        current = "pending"
        for current_state, next_state in pipeline:
            assert current == current_state
            current = machine.transition(current, next_state)

        assert current == "completed"
        assert machine.is_terminal_state(current)

    def test_failure_at_any_stage(self):
        """Test failure can occur at any processing stage."""
        stages = [
            "pending",
            "generating_content",
            "generating_topics",
            "writing_script",
            "generating_audio",
            "processing_audio",
            "concatenating_audio",
        ]

        for stage in stages:
            machine = EpisodeStateMachine()

            result = machine.transition(stage, "failed")

            assert result == "failed"
            assert machine.is_terminal_state(result)

    def test_legacy_state_transitions(self):
        """Test legacy state transitions still work."""
        machine = EpisodeStateMachine()

        # Test legacy script_generation -> audio_generation
        assert machine.can_transition("script_generation", "audio_generation")
        assert machine.can_transition("script_generation", "failed")

        # Test legacy audio_generation -> completed
        assert machine.can_transition("audio_generation", "completed")
        assert machine.can_transition("audio_generation", "failed")

    def test_multiple_independent_machines(self):
        """Test multiple state machines operate independently."""
        machine1 = EpisodeStateMachine()
        machine2 = EpisodeStateMachine()

        # Advance machine1
        machine1.transition("pending", "generating_content")
        machine1.transition("generating_content", "generating_topics")

        # Advance machine2 differently
        machine2.transition("pending", "failed")

        # Verify histories are independent
        assert machine1.transition_history == ["generating_content", "generating_topics"]
        assert machine2.transition_history == ["failed"]


class TestInvalidTransitionError:
    """Tests for InvalidTransitionError exception."""

    def test_error_message_contains_states(self):
        """Test error message contains state information."""
        machine = EpisodeStateMachine()

        try:
            machine.transition("completed", "pending")
            pytest.fail("Should have raised InvalidTransitionError")
        except InvalidTransitionError as e:
            error_message = str(e)
            assert "completed" in error_message
            assert "pending" in error_message

    def test_error_is_exception_subclass(self):
        """Test InvalidTransitionError is Exception subclass."""
        assert issubclass(InvalidTransitionError, Exception)

    def test_error_can_be_caught(self):
        """Test InvalidTransitionError can be caught."""
        machine = EpisodeStateMachine()

        caught = False
        try:
            machine.transition("completed", "pending")
        except InvalidTransitionError:
            caught = True

        assert caught is True
