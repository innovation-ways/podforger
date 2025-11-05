"""
TDD Tests for Episode State Machine

These tests MUST fail initially - they define the expected behavior before implementation.
"""
import pytest
from app.services.episode_state_machine import (
    EpisodeStateMachine,
    EpisodeStatus,
    InvalidTransitionError
)


class TestEpisodeStateMachine:
    """Test episode state machine transitions"""

    @pytest.fixture
    def state_machine(self):
        """Provide state machine instance"""
        return EpisodeStateMachine()

    def test_valid_transition_pending_to_generating_content(self, state_machine):
        """Test valid transition: pending → generating_content"""
        assert state_machine.can_transition("pending", "generating_content") is True
        next_state = state_machine.transition("pending", "generating_content")
        assert next_state == "generating_content"

    def test_valid_transition_generating_content_to_generating_topics(self, state_machine):
        """Test valid transition: generating_content → generating_topics"""
        assert state_machine.can_transition("generating_content", "generating_topics") is True
        next_state = state_machine.transition("generating_content", "generating_topics")
        assert next_state == "generating_topics"

    def test_valid_transition_to_failed_from_any_state(self, state_machine):
        """Test valid transition: any state → failed"""
        states = [
            "pending",
            "generating_content",
            "generating_topics",
            "writing_script",
            "generating_audio",
            "processing_audio",
            "concatenating_audio"
        ]
        for state in states:
            assert state_machine.can_transition(state, "failed") is True, \
                f"Should allow transition from {state} to failed"

    def test_invalid_transition_pending_to_completed(self, state_machine):
        """Test invalid transition: pending → completed (skips required states)"""
        assert state_machine.can_transition("pending", "completed") is False

        with pytest.raises(InvalidTransitionError) as exc_info:
            state_machine.transition("pending", "completed")

        error_msg = str(exc_info.value)
        assert "pending" in error_msg
        assert "completed" in error_msg

    def test_invalid_transition_completed_to_pending(self, state_machine):
        """Test invalid transition: completed → pending (no backwards)"""
        assert state_machine.can_transition("completed", "pending") is False

        with pytest.raises(InvalidTransitionError):
            state_machine.transition("completed", "pending")

    def test_invalid_transition_completed_to_anything(self, state_machine):
        """Test terminal state: completed → nothing (terminal state)"""
        assert state_machine.can_transition("completed", "failed") is False
        assert state_machine.can_transition("completed", "pending") is False
        assert state_machine.can_transition("completed", "generating_content") is False

    def test_transition_history_tracking(self, state_machine):
        """Test state transition history is tracked"""
        history = []
        history.append(state_machine.transition("pending", "generating_content"))
        history.append(state_machine.transition("generating_content", "generating_topics"))
        history.append(state_machine.transition("generating_topics", "writing_script"))

        expected = ["generating_content", "generating_topics", "writing_script"]
        assert history == expected

    def test_get_allowed_transitions(self, state_machine):
        """Test getting list of allowed transitions from current state"""
        allowed = state_machine.get_allowed_transitions("generating_content")

        assert "generating_topics" in allowed
        assert "failed" in allowed
        assert "completed" not in allowed
        assert "pending" not in allowed

    def test_get_allowed_transitions_for_pending(self, state_machine):
        """Test allowed transitions from pending state"""
        allowed = state_machine.get_allowed_transitions("pending")

        assert "generating_content" in allowed
        assert "failed" in allowed
        assert len(allowed) == 2

    def test_is_terminal_state_completed(self, state_machine):
        """Test that completed is a terminal state"""
        assert state_machine.is_terminal_state("completed") is True

    def test_is_terminal_state_failed(self, state_machine):
        """Test that failed is a terminal state"""
        assert state_machine.is_terminal_state("failed") is True

    def test_is_not_terminal_state(self, state_machine):
        """Test that non-terminal states are identified correctly"""
        non_terminal = [
            "pending",
            "generating_content",
            "generating_topics",
            "writing_script"
        ]
        for state in non_terminal:
            assert state_machine.is_terminal_state(state) is False, \
                f"{state} should not be terminal"

    def test_invalid_state_string(self, state_machine):
        """Test handling of invalid state strings"""
        assert state_machine.can_transition("invalid_state", "pending") is False
        assert state_machine.can_transition("pending", "invalid_state") is False

    def test_complete_episode_workflow(self, state_machine):
        """Test complete episode generation workflow through all states"""
        workflow = [
            ("pending", "generating_content"),
            ("generating_content", "generating_topics"),
            ("generating_topics", "writing_script"),
            ("writing_script", "generating_audio"),
            ("generating_audio", "processing_audio"),
            ("processing_audio", "concatenating_audio"),
            ("concatenating_audio", "completed"),
        ]

        for current, next_state in workflow:
            assert state_machine.can_transition(current, next_state), \
                f"Should allow {current} → {next_state}"
            result = state_machine.transition(current, next_state)
            assert result == next_state
