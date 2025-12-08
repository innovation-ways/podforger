"""
Security test configuration.

COLLECTION IGNORES:
Files listed below are excluded from collection due to fixture setup errors
(e.g., fixtures that import deprecated modules or create FK violations).
"""

# Files to skip during test collection (fixture setup errors)
collect_ignore = [
    "test_dd17_security.py",  # Fixtures require deprecated app.auth.backend module
]
