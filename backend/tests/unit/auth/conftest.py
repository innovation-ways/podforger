"""
Conftest for auth unit tests.

Prevents loading of root conftest fixtures that import app.main.
"""
import pytest
import os
import sys
from unittest.mock import MagicMock

# Mock missing modules before any imports
# feedparser is now installed - removed mock
sys.modules['boto3'] = MagicMock()
sys.modules['langfuse'] = MagicMock()
sys.modules['openai'] = MagicMock()
sys.modules['anthropic'] = MagicMock()
sys.modules['prometheus_client'] = MagicMock()

# Set environment variables before any imports
os.environ.setdefault("SECRET_KEY", "test-secret-key-for-testing-only")
os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://podforger:dev_password@localhost:5432/podforger_test")
os.environ.setdefault("ENVIRONMENT", "test")


# Override the root conftest fixture to prevent app.main import issues
@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    """Override root conftest database setup."""
    yield
