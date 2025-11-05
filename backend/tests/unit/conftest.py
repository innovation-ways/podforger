"""
Pytest configuration for unit tests.

Unit tests should NOT require database setup.
"""

import pytest


# Override the autouse database fixture from root conftest
@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    """Override database setup for unit tests - no database needed."""
    yield
