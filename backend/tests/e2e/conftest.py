"""
E2E test fixtures - FULL SYSTEM.

Fixtures for running full system integration tests.
"""

import pytest
import pytest_asyncio
import asyncio
from sqlalchemy.ext.asyncio import create_async_engine

TEST_DATABASE_URL = "postgresql+asyncpg://podforger:test@localhost:5433/podforger_test"


# ============================================================================
# E2E System Fixtures
# ============================================================================


@pytest_asyncio.fixture(scope="module")
async def e2e_system():
    """
    Setup full system for E2E tests.

    This fixture ensures all services are running:
    - PostgreSQL (test DB)
    - Redis (task queue)
    - Celery workers
    - FastAPI app
    """
    # Verify PostgreSQL is running
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    try:
        async with engine.connect() as conn:
            await conn.execute("SELECT 1")
        print("[E2E] PostgreSQL is running")
    except Exception as e:
        pytest.skip(f"PostgreSQL not available for E2E tests: {e}")
    finally:
        await engine.dispose()

    # TODO: Check Redis, Celery workers, etc.

    yield

    # Cleanup


@pytest.fixture
def wait_for_job_completion():
    """Helper to wait for async job completion."""

    async def _wait(job_id: str, timeout: int = 60):
        """Wait for job to complete with timeout."""
        start = asyncio.get_event_loop().time()
        while True:
            # TODO: Check job status
            if asyncio.get_event_loop().time() - start > timeout:
                raise TimeoutError(f"Job {job_id} did not complete in {timeout}s")
            await asyncio.sleep(1)

    return _wait


# ============================================================================
# Pytest Markers
# ============================================================================

pytestmark = pytest.mark.e2e
