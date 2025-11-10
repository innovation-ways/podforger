"""
Pytest configuration for unit tests.

Note: Task queue unit tests require database setup, so we use the
parent conftest.py database fixtures.
"""

import pytest

# No database override - use parent conftest.py database setup
