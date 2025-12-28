"""
Custom exceptions for PodForger application.

This module contains custom exception classes for quota enforcement,
business logic violations, and domain-specific errors.
"""


class QuotaExceededException(Exception):
    """
    Raised when user exceeds quota limits.

    Used for both monthly quota exhaustion and single episode generation limits.
    """

    def __init__(
        self, message: str, quota_type: str = "monthly", remaining: int = 0, **extra_context: object
    ) -> None:
        """
        Initialize QuotaExceededException.

        Args:
            message: Human-readable error message
            quota_type: Type of quota ('monthly', 'alacarte', 'episode_limit')
            remaining: Remaining quota amount
            **extra_context: Additional context (e.g., upgrade_url, tier)
        """
        self.message = message
        self.quota_type = quota_type
        self.remaining = remaining
        self.extra_context = extra_context
        super().__init__(self.message)

    def to_dict(self) -> dict:
        """Convert exception to API-friendly dictionary."""
        return {
            "error": "QUOTA_EXCEEDED",
            "message": self.message,
            "quota_type": self.quota_type,
            "remaining": self.remaining,
            **self.extra_context,
        }


class SingleEpisodeLimitException(Exception):
    """
    Raised when user tries to generate multiple episodes simultaneously.

    Enforces the business rule: one episode generation at a time per user.
    """

    def __init__(self, processing_count: int = 1):
        """
        Initialize SingleEpisodeLimitException.

        Args:
            processing_count: Number of episodes currently processing
        """
        self.processing_count = processing_count
        self.message = (
            f"You can only generate one episode at a time. "
            f"{processing_count} episode(s) currently processing. "
            f"Please wait for your current episode to finish."
        )
        super().__init__(self.message)

    def to_dict(self) -> dict:
        """Convert exception to API-friendly dictionary."""
        return {
            "error": "SINGLE_EPISODE_LIMIT",
            "message": self.message,
            "processing_count": self.processing_count,
        }


class InsufficientQuotaError(Exception):
    """
    Raised when user has insufficient quota for requested operation.

    Similar to QuotaExceededException but used for fail-safe checks.
    """

    def __init__(self, message: str, **context: object) -> None:
        """
        Initialize InsufficientQuotaError.

        Args:
            message: Human-readable error message
            **context: Additional context
        """
        self.message = message
        self.context = context
        super().__init__(self.message)


class TooManyRequestsError(Exception):
    """
    Raised when user exceeds rate limits or concurrent operation limits.

    Used for single episode generation limit enforcement.
    """

    def __init__(self, message: str, retry_after: int | None = None) -> None:
        """
        Initialize TooManyRequestsError.

        Args:
            message: Human-readable error message
            retry_after: Seconds to wait before retrying (optional)
        """
        self.message = message
        self.retry_after = retry_after
        super().__init__(self.message)


class InsufficientArticlesError(Exception):
    """
    Raised when there are insufficient classified relevant articles for episode generation.

    F088: Used during integrated classification workflow when news segments require
    a minimum number of relevant articles but the classification process returns fewer.
    """

    def __init__(
        self,
        message: str,
        required_count: int,
        available_count: int,
        podcast_id: int | None = None,
    ):
        """
        Initialize InsufficientArticlesError.

        Args:
            message: Human-readable error message
            required_count: Minimum number of articles needed
            available_count: Number of relevant articles found
            podcast_id: Optional podcast ID for context
        """
        self.message = message
        self.required_count = required_count
        self.available_count = available_count
        self.podcast_id = podcast_id
        super().__init__(self.message)

    def to_dict(self) -> dict:
        """Convert exception to API-friendly dictionary."""
        return {
            "error": "INSUFFICIENT_ARTICLES",
            "message": self.message,
            "required_count": self.required_count,
            "available_count": self.available_count,
            "podcast_id": self.podcast_id,
        }
