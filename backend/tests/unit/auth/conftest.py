"""
Conftest for auth unit tests.

Prevents loading of root conftest fixtures that import app.main.
"""

import pytest
import os
import sys
from unittest.mock import MagicMock

# Mock missing modules before any imports
# Note: feedparser and prometheus_client are installed - no mock needed
sys.modules["boto3"] = MagicMock()
sys.modules["langfuse"] = MagicMock()
sys.modules["openai"] = MagicMock()
sys.modules["anthropic"] = MagicMock()
# prometheus_client is installed - do NOT mock it as it breaks other tests

# Set environment variables before any imports
os.environ.setdefault("SECRET_KEY", "test-secret-key-for-testing-only")
# SAFETY: Use TEST_DATABASE_URL with correct test port (5433), never main DB port (5432)
os.environ.setdefault(
    "TEST_DATABASE_URL", "postgresql+asyncpg://podforger:test@localhost:5433/podforger_test"
)
os.environ.setdefault(
    "DATABASE_URL",
    os.environ.get(
        "TEST_DATABASE_URL", "postgresql+asyncpg://podforger:test@localhost:5433/podforger_test"
    ),
)
os.environ.setdefault("ENVIRONMENT", "test")


# Override the root conftest fixture to prevent app.main import issues
@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    """Override root conftest database setup."""
    yield
