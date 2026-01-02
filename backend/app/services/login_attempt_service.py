"""
LoginAttemptService - Brute force protection for login endpoint.

This service tracks failed login attempts and implements progressive lockouts
to prevent brute force attacks on user accounts.

Lockout thresholds:
- 5 failed attempts: 15-minute lockout
- 10 failed attempts: 1-hour lockout
- 20 failed attempts: 24-hour lockout (requires admin unlock or email verification)

Tracking is done by:
- Email address (prevents attacks on single account)
- IP address (prevents distributed attacks from same source)

Implementation uses in-memory storage for speed and simplicity.
Can be upgraded to Redis for distributed deployments.

See: claudedocs/SECURITY_AUDIT_REPORT.md Section 2.3
"""

import threading
from datetime import UTC, datetime, timedelta
from typing import NamedTuple

import structlog

from app.core.config import settings

logger = structlog.get_logger(__name__)


class LockoutInfo(NamedTuple):
    """Information about a lockout status."""

    is_locked: bool
    seconds_remaining: int | None
    attempt_count: int


class AttemptRecord(NamedTuple):
    """Record of login attempts for an identifier."""

    timestamps: list[datetime]
    lockout_until: datetime | None


# Lockout thresholds: (attempt_count, lockout_duration)
LOCKOUT_THRESHOLDS = [
    (5, timedelta(minutes=15)),
    (10, timedelta(hours=1)),
    (20, timedelta(hours=24)),
]

# Time window to consider for counting attempts (rolling window)
ATTEMPT_WINDOW = timedelta(hours=24)


class LoginAttemptService:
    """
    Track and manage login attempts for brute force protection.

    Thread-safe in-memory implementation. For distributed deployments,
    consider replacing with Redis-backed storage.

    Usage:
        # Check before login
        lockout = LoginAttemptService.is_locked_out(f"email:{email}")
        if lockout.is_locked:
            raise HTTPException(429, f"Try again in {lockout.seconds_remaining} seconds")

        # On failed login
        LoginAttemptService.record_failed_attempt(f"ip:{client_ip}")
        LoginAttemptService.record_failed_attempt(f"email:{email}")

        # On successful login
        LoginAttemptService.clear_attempts(f"ip:{client_ip}")
        LoginAttemptService.clear_attempts(f"email:{email}")
    """

    # Thread-safe in-memory storage
    _lock = threading.Lock()
    _attempts: dict[str, AttemptRecord] = {}

    @classmethod
    def _cleanup_old_attempts(cls, identifier: str) -> list[datetime]:
        """
        Remove attempts older than the window and return valid ones.

        Args:
            identifier: The identifier to clean up

        Returns:
            List of timestamps within the valid window
        """
        if identifier not in cls._attempts:
            return []

        record = cls._attempts[identifier]
        cutoff = datetime.now(UTC) - ATTEMPT_WINDOW
        valid_timestamps = [ts for ts in record.timestamps if ts > cutoff]

        return valid_timestamps

    @classmethod
    def _get_lockout_duration(cls, attempt_count: int) -> timedelta | None:
        """
        Determine lockout duration based on attempt count.

        Args:
            attempt_count: Number of failed attempts

        Returns:
            Lockout duration or None if no lockout applies
        """
        applicable_lockout = None
        for threshold, duration in LOCKOUT_THRESHOLDS:
            if attempt_count >= threshold:
                applicable_lockout = duration
        return applicable_lockout

    @classmethod
    def record_failed_attempt(
        cls, identifier: str, source_ip: str | None = None
    ) -> LockoutInfo:
        """
        Record a failed login attempt and return lockout status.

        Args:
            identifier: Identifier for the attempt (e.g., "email:user@example.com" or "ip:192.168.1.1")
            source_ip: Optional source IP for logging

        Returns:
            LockoutInfo with current lockout status after recording
        """
        now = datetime.now(UTC)

        with cls._lock:
            # Clean up old attempts and add new one
            valid_timestamps = cls._cleanup_old_attempts(identifier)
            valid_timestamps.append(now)

            attempt_count = len(valid_timestamps)
            lockout_duration = cls._get_lockout_duration(attempt_count)

            if lockout_duration:
                lockout_until = now + lockout_duration
                seconds_remaining = int(lockout_duration.total_seconds())

                # Log security event
                identifier_type = "email" if identifier.startswith("email:") else "ip"
                logger.warning(
                    "login_lockout_triggered",
                    identifier_type=identifier_type,
                    attempt_count=attempt_count,
                    lockout_duration_minutes=lockout_duration.total_seconds() / 60,
                    source_ip=source_ip,
                )

                cls._attempts[identifier] = AttemptRecord(
                    timestamps=valid_timestamps, lockout_until=lockout_until
                )

                return LockoutInfo(
                    is_locked=True,
                    seconds_remaining=seconds_remaining,
                    attempt_count=attempt_count,
                )

            # No lockout triggered yet
            cls._attempts[identifier] = AttemptRecord(
                timestamps=valid_timestamps, lockout_until=None
            )

            return LockoutInfo(
                is_locked=False, seconds_remaining=None, attempt_count=attempt_count
            )

    @classmethod
    def is_locked_out(cls, identifier: str) -> LockoutInfo:
        """
        Check if identifier is currently locked out.

        Args:
            identifier: Identifier to check (e.g., "email:user@example.com" or "ip:192.168.1.1")

        Returns:
            LockoutInfo with (is_locked, seconds_remaining, attempt_count)
        """
        # Bypass rate limiting if disabled (e.g., for E2E tests)
        if not settings.RATE_LIMIT_ENABLED:
            return LockoutInfo(is_locked=False, seconds_remaining=None, attempt_count=0)

        now = datetime.now(UTC)

        with cls._lock:
            if identifier not in cls._attempts:
                return LockoutInfo(is_locked=False, seconds_remaining=None, attempt_count=0)

            record = cls._attempts[identifier]

            # Check if there's an active lockout
            if record.lockout_until and record.lockout_until > now:
                seconds_remaining = int((record.lockout_until - now).total_seconds())
                valid_timestamps = cls._cleanup_old_attempts(identifier)
                return LockoutInfo(
                    is_locked=True,
                    seconds_remaining=seconds_remaining,
                    attempt_count=len(valid_timestamps),
                )

            # No active lockout, but may have previous attempts
            valid_timestamps = cls._cleanup_old_attempts(identifier)
            return LockoutInfo(
                is_locked=False, seconds_remaining=None, attempt_count=len(valid_timestamps)
            )

    @classmethod
    def clear_attempts(cls, identifier: str) -> None:
        """
        Clear all attempts for an identifier (call on successful login).

        Args:
            identifier: Identifier to clear (e.g., "email:user@example.com" or "ip:192.168.1.1")
        """
        with cls._lock:
            if identifier in cls._attempts:
                del cls._attempts[identifier]
                logger.info("login_attempts_cleared", identifier_type=identifier.split(":")[0])

    @classmethod
    def get_remaining_attempts(cls, identifier: str) -> int:
        """
        Get remaining attempts before first lockout threshold.

        Args:
            identifier: Identifier to check

        Returns:
            Number of remaining attempts before first lockout (5)
        """
        with cls._lock:
            if identifier not in cls._attempts:
                return LOCKOUT_THRESHOLDS[0][0]  # Full allowance (5)

            valid_timestamps = cls._cleanup_old_attempts(identifier)
            first_threshold = LOCKOUT_THRESHOLDS[0][0]
            return max(0, first_threshold - len(valid_timestamps))

    @classmethod
    def get_attempt_count(cls, identifier: str) -> int:
        """
        Get current attempt count for an identifier.

        Args:
            identifier: Identifier to check

        Returns:
            Number of attempts in the current window
        """
        with cls._lock:
            valid_timestamps = cls._cleanup_old_attempts(identifier)
            return len(valid_timestamps)

    @classmethod
    def reset_all(cls) -> None:
        """
        Reset all tracking data (for testing purposes).

        WARNING: Only use in tests, never in production.
        """
        with cls._lock:
            cls._attempts.clear()
            logger.warning("login_attempt_service_reset", message="All tracking data cleared")
