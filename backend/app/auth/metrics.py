"""Authentication metrics for observability.

Prometheus metrics for monitoring authentication system.
"""
from prometheus_client import Counter, Histogram

# Login metrics
auth_login_attempts_total = Counter(
    "auth_login_attempts_total",
    "Total number of login attempts",
    ["status"]  # success, failed
)

auth_registration_total = Counter(
    "auth_registration_total",
    "Total number of user registrations",
    ["status"]  # success, failed
)

# Token metrics
auth_token_generation_total = Counter(
    "auth_token_generation_total",
    "Total number of JWT tokens generated",
    ["token_type"]  # access, refresh
)

auth_token_verification_duration_seconds = Histogram(
    "auth_token_verification_duration_seconds",
    "Time spent verifying JWT tokens"
)

# RBAC metrics
auth_permission_denied_total = Counter(
    "auth_permission_denied_total",
    "Total number of permission denied events",
    ["required_role", "endpoint"]
)

# Password reset metrics
auth_password_reset_requests_total = Counter(
    "auth_password_reset_requests_total",
    "Total number of password reset requests"
)

auth_password_reset_completed_total = Counter(
    "auth_password_reset_completed_total",
    "Total number of completed password resets"
)
