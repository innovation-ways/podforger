"""
Integration test infrastructure module.

Provides pytest hooks for one-time database setup and validation.
This runs BEFORE pytest-asyncio initializes, avoiding event loop conflicts.
"""

import os
import sys
import asyncio
import tempfile
from pathlib import Path


def setup_test_environment():
    """
    Configure test environment variables.

    Called from pytest_configure hook before any imports or fixtures.
    """
    # CRITICAL: Add tests directory to path for infrastructure imports
    project_root = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(project_root / "tests"))

    # Get test database URL
    TEST_DATABASE_URL = os.getenv(
        "TEST_DATABASE_URL",
        "postgresql+asyncpg://podforger:test@localhost:5433/podforger_test"
    )

    # CRITICAL: Set DATABASE_URL for app code
    os.environ["DATABASE_URL"] = TEST_DATABASE_URL

    # CRITICAL: Set LOCAL_STORAGE_PATH to temp directory
    TEST_STORAGE_DIR = tempfile.mkdtemp(prefix="podforger_test_storage_")
    os.environ["LOCAL_STORAGE_PATH"] = TEST_STORAGE_DIR
    os.environ["STORAGE_MODE"] = "local"

    return TEST_DATABASE_URL


def validate_and_setup_database():
    """
    Validate database and seed required data.

    Runs synchronously at session start, BEFORE pytest-asyncio event loop.
    Returns True if successful, raises exception if failed.
    """
    from sqlalchemy.ext.asyncio import create_async_engine
    from sqlalchemy import text
    from sqlalchemy.pool import NullPool

    TEST_DATABASE_URL = os.environ.get("DATABASE_URL")

    async def _validate():
        """Async validation logic."""
        engine = create_async_engine(TEST_DATABASE_URL, echo=False, poolclass=NullPool)

        try:
            # Test connection
            async with engine.begin() as conn:
                result = await conn.execute(text("SELECT 1"))
                if result.scalar() != 1:
                    raise RuntimeError("Database connection test failed")

            # Check for tables
            async with engine.begin() as conn:
                result = await conn.execute(text(
                    "SELECT COUNT(*) FROM pg_tables WHERE schemaname = 'public'"
                ))
                table_count = result.scalar()

                if table_count == 0:
                    raise RuntimeError(
                        "No tables found in database. "
                        "Run: alembic upgrade head"
                    )

            # Check for alembic_version
            async with engine.begin() as conn:
                try:
                    result = await conn.execute(text(
                        "SELECT version_num FROM alembic_version"
                    ))
                    version = result.scalar()
                    if not version:
                        print("   ⚠️  Warning: alembic_version is empty")
                except Exception:
                    print("   ⚠️  Warning: alembic_version table missing")

            print(f"   Connection: OK")
            print(f"   Tables: {table_count} found")

            return True

        finally:
            await engine.dispose()

    # Create dedicated event loop for this one-time setup
    # This completes BEFORE pytest-asyncio starts managing event loops
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

    try:
        result = loop.run_until_complete(_validate())
        return result
    finally:
        # Clean up event loop
        loop.close()


def seed_prompt_templates():
    """
    Seed prompt templates for integration tests.

    Runs once at session start, uses dedicated event loop.
    """
    from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
    from sqlalchemy.pool import NullPool
    from app.seeds.prompt_templates_seed import seed_prompts

    TEST_DATABASE_URL = os.environ.get("DATABASE_URL")

    async def _do_seed():
        engine = create_async_engine(TEST_DATABASE_URL, echo=False, poolclass=NullPool)
        Session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

        async with Session() as session:
            try:
                await seed_prompts(session)
                print("   Prompt templates: Seeded")
            except Exception as e:
                # Silently ignore if already seeded
                if "duplicate key" not in str(e).lower():
                    print(f"   Warning: Prompt template seeding: {e}")
                else:
                    print("   Prompt templates: Already seeded")

        # Dispose engine BEFORE closing loop
        await engine.dispose()

    # Use dedicated event loop
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        loop.run_until_complete(_do_seed())
    finally:
        # Ensure loop is properly closed
        try:
            loop.close()
        except Exception:
            pass


def initialize_integration_tests():
    """
    Complete integration test initialization.

    Called once at pytest session start, before any fixtures or tests run.
    Completes all async work BEFORE pytest-asyncio takes control.
    """
    print("\n" + "="*70)
    print("🔧 Initializing Integration Test Environment")
    print("="*70)

    # Step 1: Setup environment
    test_db_url = setup_test_environment()
    print(f"   Database URL: {test_db_url}")

    # Step 2: Reload app configuration with test settings
    from app.core import config as config_module
    config_module.settings = config_module.Settings()
    print("   App config: Reloaded")

    # Step 3: Reinitialize database engine
    from app.core import database as database_module
    from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
    from sqlalchemy.pool import NullPool

    test_db_url_async = test_db_url
    if test_db_url.startswith("postgresql://"):
        test_db_url_async = test_db_url.replace("postgresql://", "postgresql+asyncpg://", 1)

    database_module.engine = create_async_engine(
        test_db_url_async,
        echo=False,
        pool_pre_ping=True,
        poolclass=NullPool,
    )

    try:
        from sqlalchemy.ext.asyncio import async_sessionmaker
    except ImportError:
        from sqlalchemy.orm import sessionmaker as async_sessionmaker

    database_module.async_session_maker = async_sessionmaker(
        database_module.engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autocommit=False,
        autoflush=False,
    )
    print("   Database engine: Initialized")

    # Step 4: Import models (after engine is configured)
    from app.core.database import Base
    import app.models  # noqa: F401
    print("   Models: Loaded")

    # Step 5: Validate database
    validate_and_setup_database()

    # Step 6: Seed prompt templates
    # NOTE: Skipping prompt seeding to avoid async/event loop issues
    # Tests that need prompts should seed them explicitly
    print("   Prompt templates: Skipped (seed explicitly if needed)")

    print("="*70)
    print("✅ Integration Test Environment Ready")
    print("="*70 + "\n")

    return True
