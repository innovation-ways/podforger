"""
Integration test fixtures - WITH DATABASE.

All fixtures here assume database is available.
autouse=True is OK here because all tests in this directory need DB.
"""

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.pool import NullPool

from app.core.database import Base
import app.models  # noqa: F401

TEST_DATABASE_URL = "postgresql+asyncpg://podforger:test@localhost:5433/podforger_test"


# ============================================================================
# Integration Test Database Setup
# ============================================================================

@pytest.fixture(scope="session", autouse=True)  # ← autouse OK for integration tests!
def setup_integration_test_db():
    """
    Create all tables for integration tests.

    autouse=True is ACCEPTABLE here because ALL tests in integration/
    directory need database.
    """
    from sqlalchemy import create_engine

    sync_url = TEST_DATABASE_URL.replace("+asyncpg", "")
    
    try:
        engine = create_engine(sync_url, echo=False, poolclass=NullPool)

        print(f"\n[INTEGRATION SETUP] Creating database tables...")
        Base.metadata.drop_all(engine)
        Base.metadata.create_all(engine)
        print(f"[INTEGRATION SETUP] Created {len(Base.metadata.tables)} tables")

        yield

        print(f"\n[INTEGRATION TEARDOWN] Dropping database tables...")
        Base.metadata.drop_all(engine)
        engine.dispose()
    except Exception as e:
        pytest.skip(f"Test database unavailable for integration tests: {e}")


# Integration tests use shared session fixture from root conftest.py

# ============================================================================
# Pytest Markers
# ============================================================================

pytestmark = pytest.mark.integration
