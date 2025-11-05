"""
Episode State Machine with Transition Validation

Manages episode lifecycle through 11 states with strict validation rules.
"""
from typing import Dict, List, Set
from enum import Enum
import structlog

logger = structlog.get_logger(__name__)


class EpisodeStatus(str, Enum):
    """Episode status values"""
    PENDING = "pending"
    GENERATING_CONTENT = "generating_content"
    GENERATING_TOPICS = "generating_topics"
    WRITING_SCRIPT = "writing_script"
    GENERATING_AUDIO = "generating_audio"
    PROCESSING_AUDIO = "processing_audio"
    CONCATENATING_AUDIO = "concatenating_audio"
    COMPLETED = "completed"
    FAILED = "failed"
    # Legacy states (for backward compatibility)
    SCRIPT_GENERATION = "script_generation"
    AUDIO_GENERATION = "audio_generation"


class InvalidTransitionError(Exception):
    """Raised when attempting invalid state transition"""
    pass


class EpisodeStateMachine:
    """
    Episode state machine with valid transition rules

    State transition graph:
        pending → generating_content → generating_topics → writing_script
        → generating_audio → processing_audio → concatenating_audio → completed

        Any state → failed (error handling)
    """

    # Valid state transitions: current_state → [allowed_next_states]
    TRANSITIONS: Dict[EpisodeStatus, Set[EpisodeStatus]] = {
        EpisodeStatus.PENDING: {
            EpisodeStatus.GENERATING_CONTENT,
            EpisodeStatus.FAILED
        },
        EpisodeStatus.GENERATING_CONTENT: {
            EpisodeStatus.GENERATING_TOPICS,
            EpisodeStatus.FAILED
        },
        EpisodeStatus.GENERATING_TOPICS: {
            EpisodeStatus.WRITING_SCRIPT,
            EpisodeStatus.FAILED
        },
        EpisodeStatus.WRITING_SCRIPT: {
            EpisodeStatus.GENERATING_AUDIO,
            EpisodeStatus.FAILED
        },
        EpisodeStatus.GENERATING_AUDIO: {
            EpisodeStatus.PROCESSING_AUDIO,
            EpisodeStatus.FAILED
        },
        EpisodeStatus.PROCESSING_AUDIO: {
            EpisodeStatus.CONCATENATING_AUDIO,
            EpisodeStatus.FAILED
        },
        EpisodeStatus.CONCATENATING_AUDIO: {
            EpisodeStatus.COMPLETED,
            EpisodeStatus.FAILED
        },
        EpisodeStatus.COMPLETED: set(),  # Terminal state
        EpisodeStatus.FAILED: set(),  # Terminal state
        # Legacy states
        EpisodeStatus.SCRIPT_GENERATION: {
            EpisodeStatus.AUDIO_GENERATION,
            EpisodeStatus.FAILED
        },
        EpisodeStatus.AUDIO_GENERATION: {
            EpisodeStatus.COMPLETED,
            EpisodeStatus.FAILED
        }
    }

    def __init__(self):
        self.transition_history: List[str] = []

    def can_transition(self, current_state: str, new_state: str) -> bool:
        """
        Check if transition is valid

        Args:
            current_state: Current episode status
            new_state: Target episode status

        Returns:
            True if transition is allowed, False otherwise
        """
        try:
            current = EpisodeStatus(current_state)
            new = EpisodeStatus(new_state)
        except ValueError:
            logger.error(
                "invalid_episode_status",
                current_state=current_state,
                new_state=new_state
            )
            return False

        allowed = self.TRANSITIONS.get(current, set())
        return new in allowed

    def transition(self, current_state: str, new_state: str) -> str:
        """
        Execute state transition with validation

        Args:
            current_state: Current episode status
            new_state: Target episode status

        Returns:
            new_state if transition is valid

        Raises:
            InvalidTransitionError: If transition is not allowed
        """
        if not self.can_transition(current_state, new_state):
            allowed_transitions = self.get_allowed_transitions(current_state)
            logger.error(
                "invalid_state_transition",
                current_state=current_state,
                new_state=new_state,
                allowed_transitions=allowed_transitions
            )
            raise InvalidTransitionError(
                f"Invalid transition: {current_state} → {new_state}. "
                f"Allowed transitions: {allowed_transitions}"
            )

        self.transition_history.append(new_state)
        logger.info(
            "episode_state_transition",
            current_state=current_state,
            new_state=new_state
        )
        return new_state

    def get_allowed_transitions(self, current_state: str) -> List[str]:
        """Get list of allowed transitions from current state"""
        try:
            current = EpisodeStatus(current_state)
        except ValueError:
            return []

        allowed = self.TRANSITIONS.get(current, set())
        return [s.value for s in allowed]

    def is_terminal_state(self, state: str) -> bool:
        """Check if state is terminal (no further transitions)"""
        return state in [EpisodeStatus.COMPLETED.value, EpisodeStatus.FAILED.value]
