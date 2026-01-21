"""
Unit test fixtures - NO DATABASE.

All fixtures here provide mocks and test data builders.
"""

import os

# Set dummy DATABASE_URL for unit tests (required by settings validation)
# This is set before any imports to avoid validation errors
os.environ.setdefault("DATABASE_URL", "postgresql://test:test@localhost/test")

import pytest
from unittest.mock import AsyncMock, MagicMock
from datetime import datetime

# ============================================================================
# Mock Database Session
# ============================================================================


@pytest.fixture
def mock_db_session():
    """Mock database session for unit tests."""
    session = AsyncMock()
    session.add = MagicMock()
    session.commit = AsyncMock()
    session.rollback = AsyncMock()
    session.refresh = AsyncMock()
    session.execute = AsyncMock()
    session.close = AsyncMock()
    session.flush = AsyncMock()
    return session


# ============================================================================
# Test Data Factories
# ============================================================================


@pytest.fixture
def podcast_factory():
    """Factory for creating test podcast data."""

    def _create_podcast(**kwargs):
        defaults = {
            "podcast_id": 1,
            "user_id": 1,
            "title": "Test Podcast",
            "description": "Test Description",
            "language_code": "en",
            "target_duration_minutes": 15,
            "is_active": True,
            "created_date": datetime.now(),
        }
        defaults.update(kwargs)
        return defaults

    return _create_podcast


# ============================================================================
# Pytest Markers
# ============================================================================

pytestmark = pytest.mark.unit
