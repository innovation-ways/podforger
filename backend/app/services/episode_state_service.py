"""
Episode State Machine Service.

Provides state transition validation logic and state machine enforcement.
Separates business logic from API layer for better testability.
"""


class EpisodeStateService:
    """Service for episode state machine logic"""

    # Valid state transitions mapping
    VALID_TRANSITIONS: dict[str, list[str]] = {
        "pending": [
            # Admin can skip steps for manual override
            "generating_content",
            "generating_topics",
            "writing_script",
            "generating_audio",
            "processing_audio",
            "concatenating_audio",
            "completed",
            "failed",
            "cancelled",
        ],
        "generating_content": ["generating_topics", "failed", "cancelled"],
        "generating_topics": ["writing_script", "failed", "cancelled"],
        "writing_script": ["generating_audio", "failed", "cancelled"],
        "generating_audio": ["processing_audio", "failed", "cancelled"],
        "processing_audio": ["concatenating_audio", "failed", "cancelled"],
        "concatenating_audio": ["completed", "failed", "cancelled"],
        "completed": ["archived"],
        "failed": ["pending"],  # Via retry only
        "cancelled": [],  # Terminal state
        "archived": [],  # Terminal state
    }

    # All valid episode states
    VALID_STATES: set[str] = {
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

    # States allowed for bulk operations (safe to batch update)
    BULK_SAFE_STATES: set[str] = {"cancelled", "archived", "pending", "failed"}

    # Terminal states (no further transitions)
    TERMINAL_STATES: set[str] = {"cancelled", "archived"}

    @classmethod
    def validate_transition(cls, current_state: str, new_state: str) -> None:
        """
        Validate state transition is allowed.

        Args:
            current_state: Current episode state
            new_state: Target state to transition to

        Raises:
            ValueError: If transition is invalid
        """
        # Validate states exist
        if current_state not in cls.VALID_STATES:
            raise ValueError(f"Invalid current state: {current_state}")

        if new_state not in cls.VALID_STATES:
            raise ValueError(f"Invalid target state: {new_state}")

        # Check if transition allowed
        allowed_transitions = cls.VALID_TRANSITIONS.get(current_state, [])

        if new_state not in allowed_transitions:
            raise ValueError(
                f"Invalid transition from '{current_state}' to '{new_state}'. "
                f"Allowed transitions: {', '.join(allowed_transitions) if allowed_transitions else 'none'}"
            )

    @classmethod
    def is_terminal_state(cls, state: str) -> bool:
        """Check if state is terminal (no further transitions)"""
        return state in cls.TERMINAL_STATES

    @classmethod
    def is_bulk_safe_state(cls, state: str) -> bool:
        """Check if state is safe for bulk operations"""
        return state in cls.BULK_SAFE_STATES

    @classmethod
    def get_next_states(cls, current_state: str) -> list[str]:
        """Get list of valid next states from current state"""
        if current_state not in cls.VALID_STATES:
            raise ValueError(f"Invalid state: {current_state}")
        return cls.VALID_TRANSITIONS.get(current_state, [])

    @classmethod
    def is_retryable(cls, state: str) -> bool:
        """Check if episode in this state can be retried"""
        return state == "failed"
