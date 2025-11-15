"""
Conftest for services unit tests.

Minimal setup for unit tests - no database required.
"""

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
    session.delete = AsyncMock()
    session.commit = AsyncMock()
    session.rollback = AsyncMock()
    session.refresh = AsyncMock()
    session.execute = AsyncMock()
    session.flush = AsyncMock()
    session.close = AsyncMock()
    return session


# ============================================================================
# Pytest Markers
# ============================================================================

pytestmark = pytest.mark.unit
