"""
Integration test fixtures - WITH DATABASE.

All fixtures here assume database is available.
autouse=True is OK here because all tests in this directory need DB.
"""

import os
import pytest
import asyncio

# CRITICAL: Set test database URL BEFORE importing any app code
# This prevents Settings from loading the main database URL from .env
TEST_DATABASE_URL = "postgresql+asyncpg://podforger:test@localhost:5433/podforger_test"
os.environ["DATABASE_URL"] = TEST_DATABASE_URL

# Now safe to import app code
from sqlalchemy import create_engine
from sqlalchemy.pool import NullPool
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from app.core.database import Base
import app.models  # noqa: F401

# ============================================================================
# Integration Test Database Setup
# ============================================================================

async def _seed_prompt_templates():
    """Helper function to seed prompt templates asynchronously."""
    from app.seeds.prompt_templates_seed import seed_prompts

    async_engine = create_async_engine(TEST_DATABASE_URL, echo=False, poolclass=NullPool)
    async_session_maker = sessionmaker(
        async_engine, class_=AsyncSession, expire_on_commit=False
    )

    async with async_session_maker() as session:
        try:
            await seed_prompts(session)
            # seed_prompts already commits, so just flush to ensure write
            await session.flush()
        except Exception as e:
            print(f"[ERROR] Failed to seed prompt templates: {e}")
            await session.rollback()
            raise

    await async_engine.dispose()


@pytest.fixture(scope="session", autouse=True)
def setup_integration_test_db():
    """
    Create all tables for integration tests and seed prompt templates.

    autouse=True is ACCEPTABLE here because ALL tests in integration/
    directory need database.
    """
    sync_url = TEST_DATABASE_URL.replace("+asyncpg", "")

    try:
        engine = create_engine(sync_url, echo=False, poolclass=NullPool)
        print(f"\n[INTEGRATION SETUP] Creating database tables...")
        Base.metadata.drop_all(engine)
        Base.metadata.create_all(engine)
        print(f"[INTEGRATION SETUP] Created {len(Base.metadata.tables)} tables")

        # Seed prompt templates
        print(f"[INTEGRATION SETUP] Seeding prompt templates...")
        asyncio.run(_seed_prompt_templates())
        print(f"[INTEGRATION SETUP] Prompt templates seeded")

        yield

        print(f"\n[INTEGRATION TEARDOWN] Dropping database tables...")
        Base.metadata.drop_all(engine)
        engine.dispose()
    except Exception as e:
        pytest.skip(f"Test database unavailable for integration tests: {e}")


# ============================================================================
# Pytest Markers
# ============================================================================

pytestmark = pytest.mark.integration
