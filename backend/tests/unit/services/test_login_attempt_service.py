"""
Unit tests for LoginAttemptService (Brute Force Protection).

Tests login attempt tracking, progressive lockouts, and lockout expiration.

Lockout thresholds:
- 5 failed attempts: 15-minute lockout
- 10 failed attempts: 1-hour lockout
- 20 failed attempts: 24-hour lockout

See: claudedocs/SECURITY_AUDIT_REPORT.md Section 2.3
"""

from datetime import UTC, datetime, timedelta
from unittest.mock import patch

import pytest

from app.core.config import settings
from app.services.login_attempt_service import (
    ATTEMPT_WINDOW,
    LOCKOUT_THRESHOLDS,
    LoginAttemptService,
)


@pytest.fixture(autouse=True)
def enable_rate_limiting():
    """
    Enable rate limiting for these tests.

    The global conftest disables rate limiting to avoid interference with other tests,
    but these tests specifically need it enabled to test brute force protection.
    """
    original_value = settings.RATE_LIMIT_ENABLED
    settings.RATE_LIMIT_ENABLED = True
    yield
    settings.RATE_LIMIT_ENABLED = original_value


class TestLoginAttemptServiceConstants:
    """Tests for service constants and configuration."""

    def test_lockout_thresholds_defined(self):
        """Test lockout thresholds are properly defined."""
        assert len(LOCKOUT_THRESHOLDS) == 3
        assert LOCKOUT_THRESHOLDS[0] == (5, timedelta(minutes=15))
        assert LOCKOUT_THRESHOLDS[1] == (10, timedelta(hours=1))
        assert LOCKOUT_THRESHOLDS[2] == (20, timedelta(hours=24))

    def test_attempt_window_is_24_hours(self):
        """Test attempt window is 24 hours."""
        assert ATTEMPT_WINDOW == timedelta(hours=24)


class TestLoginAttemptServiceBasic:
    """Basic functionality tests for LoginAttemptService."""

    @pytest.fixture(autouse=True)
    def reset_service(self):
        """Reset service state before and after each test."""
        LoginAttemptService.reset_all()
        yield
        LoginAttemptService.reset_all()

    def test_no_lockout_on_first_attempt(self):
        """Test first login attempt is not locked out."""
        lockout = LoginAttemptService.is_locked_out("email:test@example.com")
        assert lockout.is_locked is False
        assert lockout.seconds_remaining is None
        assert lockout.attempt_count == 0

    def test_record_single_attempt(self):
        """Test recording a single failed attempt."""
        result = LoginAttemptService.record_failed_attempt("email:test@example.com")
        assert result.is_locked is False
        assert result.attempt_count == 1

    def test_get_attempt_count_after_failures(self):
        """Test attempt count increments correctly."""
        for i in range(3):
            LoginAttemptService.record_failed_attempt("email:test@example.com")

        count = LoginAttemptService.get_attempt_count("email:test@example.com")
        assert count == 3

    def test_clear_attempts_removes_all(self):
        """Test clearing attempts removes all tracking data."""
        for _ in range(3):
            LoginAttemptService.record_failed_attempt("email:test@example.com")

        LoginAttemptService.clear_attempts("email:test@example.com")

        count = LoginAttemptService.get_attempt_count("email:test@example.com")
        assert count == 0

    def test_get_remaining_attempts_full(self):
        """Test remaining attempts when no failures recorded."""
        remaining = LoginAttemptService.get_remaining_attempts("email:new@example.com")
        assert remaining == 5

    def test_get_remaining_attempts_after_some_failures(self):
        """Test remaining attempts decreases with failures."""
        for _ in range(2):
            LoginAttemptService.record_failed_attempt("email:test@example.com")

        remaining = LoginAttemptService.get_remaining_attempts("email:test@example.com")
        assert remaining == 3

    def test_get_remaining_attempts_at_limit(self):
        """Test remaining attempts is 0 at lockout threshold."""
        for _ in range(5):
            LoginAttemptService.record_failed_attempt("email:test@example.com")

        remaining = LoginAttemptService.get_remaining_attempts("email:test@example.com")
        assert remaining == 0


class TestLoginAttemptServiceLockoutThresholds:
    """Tests for progressive lockout thresholds."""

    @pytest.fixture(autouse=True)
    def reset_service(self):
        """Reset service state before and after each test."""
        LoginAttemptService.reset_all()
        yield
        LoginAttemptService.reset_all()

    def test_no_lockout_at_4_attempts(self):
        """Test 4 attempts does not trigger lockout."""
        for _ in range(4):
            result = LoginAttemptService.record_failed_attempt("email:test@example.com")

        assert result.is_locked is False
        assert result.attempt_count == 4

    def test_lockout_at_5_attempts(self):
        """Test 5th attempt triggers 15-minute lockout."""
        for _ in range(5):
            result = LoginAttemptService.record_failed_attempt("email:test@example.com")

        assert result.is_locked is True
        assert result.attempt_count == 5
        # Should be approximately 15 minutes (900 seconds)
        assert 890 <= result.seconds_remaining <= 900

    def test_lockout_at_10_attempts(self):
        """Test 10th attempt triggers 1-hour lockout."""
        for _ in range(10):
            result = LoginAttemptService.record_failed_attempt("email:test@example.com")

        assert result.is_locked is True
        assert result.attempt_count == 10
        # Should be approximately 1 hour (3600 seconds)
        assert 3590 <= result.seconds_remaining <= 3600

    def test_lockout_at_20_attempts(self):
        """Test 20th attempt triggers 24-hour lockout."""
        for _ in range(20):
            result = LoginAttemptService.record_failed_attempt("email:test@example.com")

        assert result.is_locked is True
        assert result.attempt_count == 20
        # Should be approximately 24 hours (86400 seconds)
        assert 86390 <= result.seconds_remaining <= 86400

    def test_lockout_persists_beyond_threshold(self):
        """Test lockout remains after more attempts past threshold."""
        for _ in range(7):
            LoginAttemptService.record_failed_attempt("email:test@example.com")

        lockout = LoginAttemptService.is_locked_out("email:test@example.com")
        assert lockout.is_locked is True
        assert lockout.attempt_count == 7


class TestLoginAttemptServiceLockoutExpiration:
    """Tests for lockout expiration behavior."""

    @pytest.fixture(autouse=True)
    def reset_service(self):
        """Reset service state before and after each test."""
        LoginAttemptService.reset_all()
        yield
        LoginAttemptService.reset_all()

    def test_lockout_expires_after_duration(self):
        """Test lockout expires after specified duration."""
        # Record 5 attempts to trigger lockout
        for _ in range(5):
            LoginAttemptService.record_failed_attempt("email:test@example.com")

        # Verify locked
        lockout = LoginAttemptService.is_locked_out("email:test@example.com")
        assert lockout.is_locked is True

        # Fast-forward time past lockout duration (16 minutes)
        future_time = datetime.now(UTC) + timedelta(minutes=16)
        with patch(
            "app.services.login_attempt_service.datetime"
        ) as mock_datetime:
            mock_datetime.now.return_value = future_time
            mock_datetime.side_effect = lambda *args, **kwargs: datetime(*args, **kwargs)

            lockout = LoginAttemptService.is_locked_out("email:test@example.com")
            assert lockout.is_locked is False

    def test_attempt_window_cleanup(self):
        """Test old attempts are cleaned up after 24 hours."""
        # Record attempts
        for _ in range(3):
            LoginAttemptService.record_failed_attempt("email:test@example.com")

        # Fast-forward time past attempt window (25 hours)
        future_time = datetime.now(UTC) + timedelta(hours=25)
        with patch(
            "app.services.login_attempt_service.datetime"
        ) as mock_datetime:
            mock_datetime.now.return_value = future_time
            mock_datetime.side_effect = lambda *args, **kwargs: datetime(*args, **kwargs)

            count = LoginAttemptService.get_attempt_count("email:test@example.com")
            assert count == 0


class TestLoginAttemptServiceIpTracking:
    """Tests for IP address tracking."""

    @pytest.fixture(autouse=True)
    def reset_service(self):
        """Reset service state before and after each test."""
        LoginAttemptService.reset_all()
        yield
        LoginAttemptService.reset_all()

    def test_ip_tracking_independent_of_email(self):
        """Test IP tracking is independent of email tracking."""
        # Record attempts for email
        for _ in range(3):
            LoginAttemptService.record_failed_attempt("email:test@example.com")

        # Record attempts for IP
        for _ in range(2):
            LoginAttemptService.record_failed_attempt("ip:192.168.1.1")

        email_count = LoginAttemptService.get_attempt_count("email:test@example.com")
        ip_count = LoginAttemptService.get_attempt_count("ip:192.168.1.1")

        assert email_count == 3
        assert ip_count == 2

    def test_ip_lockout_at_5_attempts(self):
        """Test IP address lockout at 5 failed attempts."""
        for _ in range(5):
            result = LoginAttemptService.record_failed_attempt("ip:192.168.1.1")

        assert result.is_locked is True
        assert result.attempt_count == 5

    def test_clearing_ip_does_not_affect_email(self):
        """Test clearing IP attempts doesn't affect email tracking."""
        for _ in range(3):
            LoginAttemptService.record_failed_attempt("email:test@example.com")
        for _ in range(3):
            LoginAttemptService.record_failed_attempt("ip:192.168.1.1")

        LoginAttemptService.clear_attempts("ip:192.168.1.1")

        email_count = LoginAttemptService.get_attempt_count("email:test@example.com")
        ip_count = LoginAttemptService.get_attempt_count("ip:192.168.1.1")

        assert email_count == 3
        assert ip_count == 0


class TestLoginAttemptServiceConcurrency:
    """Tests for thread-safety and concurrent access."""

    @pytest.fixture(autouse=True)
    def reset_service(self):
        """Reset service state before and after each test."""
        LoginAttemptService.reset_all()
        yield
        LoginAttemptService.reset_all()

    def test_reset_all_clears_everything(self):
        """Test reset_all clears all tracking data."""
        # Record various attempts
        LoginAttemptService.record_failed_attempt("email:user1@example.com")
        LoginAttemptService.record_failed_attempt("email:user2@example.com")
        LoginAttemptService.record_failed_attempt("ip:192.168.1.1")
        LoginAttemptService.record_failed_attempt("ip:10.0.0.1")

        # Reset all
        LoginAttemptService.reset_all()

        # Verify all are cleared
        assert LoginAttemptService.get_attempt_count("email:user1@example.com") == 0
        assert LoginAttemptService.get_attempt_count("email:user2@example.com") == 0
        assert LoginAttemptService.get_attempt_count("ip:192.168.1.1") == 0
        assert LoginAttemptService.get_attempt_count("ip:10.0.0.1") == 0


class TestLoginAttemptServiceIntegrationScenarios:
    """Integration-style tests for realistic usage scenarios."""

    @pytest.fixture(autouse=True)
    def reset_service(self):
        """Reset service state before and after each test."""
        LoginAttemptService.reset_all()
        yield
        LoginAttemptService.reset_all()

    def test_successful_login_clears_attempts(self):
        """Test successful login clears all attempts for email and IP."""
        email_id = "email:user@example.com"
        ip_id = "ip:192.168.1.1"

        # Record some failed attempts
        for _ in range(4):
            LoginAttemptService.record_failed_attempt(email_id)
            LoginAttemptService.record_failed_attempt(ip_id)

        # Simulate successful login
        LoginAttemptService.clear_attempts(email_id)
        LoginAttemptService.clear_attempts(ip_id)

        # Verify cleared
        assert LoginAttemptService.get_attempt_count(email_id) == 0
        assert LoginAttemptService.get_attempt_count(ip_id) == 0
        assert not LoginAttemptService.is_locked_out(email_id).is_locked
        assert not LoginAttemptService.is_locked_out(ip_id).is_locked

    def test_attacker_blocked_victim_can_login(self):
        """Test blocking one email doesn't affect other users from same IP."""
        attacker_email = "email:attacker@example.com"
        victim_email = "email:victim@example.com"
        shared_ip = "ip:192.168.1.1"

        # Attacker tries 5 times on their email (locked out)
        for _ in range(5):
            LoginAttemptService.record_failed_attempt(attacker_email)

        # Verify attacker's email is locked
        assert LoginAttemptService.is_locked_out(attacker_email).is_locked is True

        # Victim's email should not be locked (independent tracking)
        assert LoginAttemptService.is_locked_out(victim_email).is_locked is False

    def test_distributed_attack_from_same_ip(self):
        """Test distributed attacks from same IP are eventually blocked."""
        ip_id = "ip:192.168.1.1"

        # Different emails attacked from same IP
        emails = [f"email:user{i}@example.com" for i in range(5)]

        # One attempt per email (won't trigger per-email lockout)
        for email in emails:
            LoginAttemptService.record_failed_attempt(email)

        # But 5 attempts from same IP triggers IP lockout
        for _ in range(5):
            LoginAttemptService.record_failed_attempt(ip_id)

        # IP should be locked
        assert LoginAttemptService.is_locked_out(ip_id).is_locked is True

    def test_lockout_retry_after_header_value(self):
        """Test lockout returns correct seconds for Retry-After header."""
        for _ in range(5):
            LoginAttemptService.record_failed_attempt("email:test@example.com")

        lockout = LoginAttemptService.is_locked_out("email:test@example.com")

        # Should be approximately 15 minutes for first threshold
        assert lockout.is_locked is True
        assert lockout.seconds_remaining is not None
        assert lockout.seconds_remaining > 0
        assert lockout.seconds_remaining <= 900  # Max 15 minutes

    def test_progressive_lockout_increases_duration(self):
        """Test lockout duration increases with more attempts."""
        email_id = "email:persistent_attacker@example.com"

        # 5 attempts = 15 min
        for _ in range(5):
            result = LoginAttemptService.record_failed_attempt(email_id)
        first_lockout = result.seconds_remaining
        assert 890 <= first_lockout <= 900

        # 10 attempts = 1 hour
        for _ in range(5):
            result = LoginAttemptService.record_failed_attempt(email_id)
        second_lockout = result.seconds_remaining
        assert 3590 <= second_lockout <= 3600

        # 20 attempts = 24 hours
        for _ in range(10):
            result = LoginAttemptService.record_failed_attempt(email_id)
        third_lockout = result.seconds_remaining
        assert 86390 <= third_lockout <= 86400
