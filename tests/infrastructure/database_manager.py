"""
Test Database Manager

Handles database lifecycle, validation, and operations for integration tests.
Ensures database is ready before tests run and provides transaction isolation.
"""
import asyncio
import os
import subprocess
import sys
from pathlib import Path
from typing import Optional, Dict, Tuple
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, AsyncEngine
from sqlalchemy.orm import sessionmaker
from sqlalchemy import text


class TestDatabaseManager:
    """
    Manages test database lifecycle and validation.

    Responsibilities:
    - Verify database connection
    - Check migrations are up to date
    - Validate schema integrity
    - Provide rebuild capability
    - Manage database sessions with transaction isolation
    """

    def __init__(self, database_url: str, backend_path: Path):
        """
        Initialize database manager.

        Args:
            database_url: PostgreSQL connection URL
            backend_path: Path to backend directory (for alembic commands)
        """
        self.database_url = database_url
        self.backend_path = backend_path
        self.engine: Optional[AsyncEngine] = None
        self.session_factory: Optional[sessionmaker] = None

        # Auto-detect virtual environment Python
        self.venv_python = self._get_venv_python()

    def _get_venv_python(self) -> str:
        """
        Get path to virtual environment Python.

        Automatically detects the backend venv to ensure alembic commands
        use the correct Python with all dependencies installed.

        Returns:
            Path to venv Python, or system Python as fallback
        """
        venv_python = self.backend_path / ".venv" / "bin" / "python"
        if venv_python.exists():
            return str(venv_python)

        # Fallback to system Python if venv not found (shouldn't happen)
        print(f"⚠️  Warning: Backend venv not found at {venv_python}")
        print(f"   Using system Python: {sys.executable}")
        return sys.executable

    async def verify_connection(self) -> Tuple[bool, str]:
        """
        Verify database is accessible.

        Returns:
            (success: bool, message: str)
        """
        try:
            engine = create_async_engine(self.database_url, echo=False)
            async with engine.connect() as conn:
                result = await conn.execute(text("SELECT 1"))
                result.fetchone()  # fetchone() is synchronous in SQLAlchemy 2.0 async
            await engine.dispose()
            return True, "✓ Database connection successful"
        except Exception as e:
            error_msg = str(e)
            if "Connection refused" in error_msg:
                return False, (
                    f"✗ Database connection failed: Connection refused\n"
                    f"  Location: verify_connection() in database_manager.py\n"
                    f"  Issue: Cannot connect to PostgreSQL server\n"
                    f"  Is PostgreSQL running?\n"
                    f"  URL: {self._sanitize_url(self.database_url)}"
                )
            return False, (
                f"✗ Database connection failed: {error_msg}\n"
                f"  Location: verify_connection() in database_manager.py\n"
                f"  URL: {self._sanitize_url(self.database_url)}"
            )

    async def verify_migrations(self) -> Tuple[bool, str]:
        """
        Verify alembic migrations are up to date.

        Returns:
            (success: bool, message: str)
        """
        try:
            # Set DATABASE_URL environment variable to ensure alembic uses test database
            env = os.environ.copy()
            env['DATABASE_URL'] = self.database_url

            # Check current alembic version (use venv Python to ensure dependencies)
            result = subprocess.run(
                [self.venv_python, "-m", "alembic", "current"],
                cwd=str(self.backend_path),
                capture_output=True,
                text=True,
                timeout=30,
                env=env
            )

            if result.returncode != 0:
                return False, (
                    f"✗ Failed to check migration status: {result.stderr.strip()}\n"
                    f"  Location: verify_migrations() in database_manager.py\n"
                    f"  Command: alembic current\n"
                    f"  Working directory: {self.backend_path}"
                )

            current_output = result.stdout.strip()

            # Check latest version (use venv Python)
            result = subprocess.run(
                [self.venv_python, "-m", "alembic", "heads"],
                cwd=str(self.backend_path),
                capture_output=True,
                text=True,
                timeout=30,
                env=env
            )

            if result.returncode != 0:
                return False, (
                    f"✗ Failed to get latest migration: {result.stderr.strip()}\n"
                    f"  Location: verify_migrations() in database_manager.py\n"
                    f"  Command: alembic heads\n"
                    f"  Working directory: {self.backend_path}"
                )

            latest_output = result.stdout.strip()

            # Extract revision IDs (handle various output formats)
            current_rev = self._extract_revision(current_output)
            latest_rev = self._extract_revision(latest_output)

            if not current_rev:
                return False, (
                    f"✗ No migrations applied!\n"
                    f"  Location: verify_migrations() in database_manager.py\n"
                    f"  Issue: Database has no migration version\n"
                    f"  Run: podtest db migrate"
                )

            if current_rev != latest_rev:
                return False, (
                    f"✗ Migrations out of date!\n"
                    f"  Location: verify_migrations() in database_manager.py\n"
                    f"  Current: {current_rev}\n"
                    f"  Latest:  {latest_rev}\n"
                    f"  Run: podtest db migrate"
                )

            return True, f"✓ Migrations up to date ({current_rev})"

        except subprocess.TimeoutExpired:
            return False, (
                f"✗ Migration check timed out\n"
                f"  Location: verify_migrations() in database_manager.py\n"
                f"  Issue: alembic command took longer than 30 seconds"
            )
        except Exception as e:
            return False, (
                f"✗ Migration check failed: {str(e)}\n"
                f"  Location: verify_migrations() in database_manager.py"
            )

    async def verify_tables_exist(self) -> Tuple[bool, str]:
        """
        Verify expected database tables exist.

        Returns:
            (success: bool, message: str)
        """
        try:
            engine = create_async_engine(self.database_url, echo=False)
            async with engine.connect() as conn:
                result = await conn.execute(text("""
                    SELECT COUNT(*)
                    FROM information_schema.tables
                    WHERE table_schema = 'public'
                    AND table_type = 'BASE TABLE'
                """))
                row = result.fetchone()  # fetchone() is synchronous in SQLAlchemy 2.0 async
                count = row[0] if row else 0

            await engine.dispose()

            # According to docs/db_datamodel.md: 18 tables
            expected_tables = 18

            if count < expected_tables:
                return False, (
                    f"✗ Expected {expected_tables} tables, found {count}\n"
                    f"  Location: verify_tables_exist() in database_manager.py\n"
                    f"  Issue: Database schema incomplete!\n"
                    f"  Run: podtest db rebuild"
                )

            return True, f"✓ All {count} tables exist"

        except Exception as e:
            return False, (
                f"✗ Table verification failed: {str(e)}\n"
                f"  Location: verify_tables_exist() in database_manager.py"
            )

    async def rebuild_database(self) -> Tuple[bool, str]:
        """
        Nuclear option: Drop all tables and rebuild from scratch.

        WARNING: This destroys all test data!

        Returns:
            (success: bool, message: str)
        """
        try:
            print("🔥 Rebuilding database from scratch...")

            # Drop all tables using raw SQL (faster than SQLAlchemy)
            engine = create_async_engine(self.database_url, echo=False)
            async with engine.begin() as conn:
                print("  Dropping all tables...")

                # Get all tables
                result = await conn.execute(text("""
                    SELECT tablename
                    FROM pg_tables
                    WHERE schemaname = 'public'
                """))
                tables = [row[0] for row in result.fetchall()]

                # Drop each table with CASCADE
                for table in tables:
                    await conn.execute(text(f'DROP TABLE IF EXISTS "{table}" CASCADE'))

                # Drop alembic version table
                await conn.execute(text('DROP TABLE IF EXISTS alembic_version CASCADE'))

                print(f"  ✓ Dropped {len(tables)} tables")

            await engine.dispose()

            # Run all migrations from scratch
            print("  Running migrations...")

            # Set DATABASE_URL environment variable to ensure alembic uses test database
            env = os.environ.copy()
            env['DATABASE_URL'] = self.database_url

            result = subprocess.run(
                [self.venv_python, "-m", "alembic", "upgrade", "head"],
                cwd=str(self.backend_path),
                capture_output=True,
                text=True,
                timeout=120,
                env=env
            )

            if result.returncode != 0:
                return False, (
                    f"✗ Migration failed: {result.stderr.strip()}\n"
                    f"  Location: rebuild_database() in database_manager.py\n"
                    f"  Command: {self.venv_python} -m alembic upgrade head\n"
                    f"  Working directory: {self.backend_path}"
                )

            print("  ✓ Migrations applied")

            # Verify tables created
            success, message = await self.verify_tables_exist()
            if not success:
                return False, (
                    f"✗ Rebuild failed: {message}\n"
                    f"  Location: rebuild_database() in database_manager.py"
                )

            return True, "✓ Database rebuilt successfully"

        except subprocess.TimeoutExpired:
            return False, (
                f"✗ Rebuild timed out (migrations took >2 minutes)\n"
                f"  Location: rebuild_database() in database_manager.py\n"
                f"  Issue: alembic upgrade head took longer than 120 seconds"
            )
        except Exception as e:
            return False, (
                f"✗ Rebuild failed: {str(e)}\n"
                f"  Location: rebuild_database() in database_manager.py"
            )

    async def run_migrations(self) -> Tuple[bool, str]:
        """
        Apply pending migrations.

        Returns:
            (success: bool, message: str)
        """
        try:
            print("Applying migrations...")

            # Set DATABASE_URL environment variable to ensure alembic uses test database
            env = os.environ.copy()
            env['DATABASE_URL'] = self.database_url

            result = subprocess.run(
                [self.venv_python, "-m", "alembic", "upgrade", "head"],
                cwd=str(self.backend_path),
                capture_output=True,
                text=True,
                timeout=120,
                env=env
            )

            if result.returncode != 0:
                return False, (
                    f"✗ Migration failed: {result.stderr.strip()}\n"
                    f"  Location: run_migrations() in database_manager.py\n"
                    f"  Command: {self.venv_python} -m alembic upgrade head\n"
                    f"  Working directory: {self.backend_path}"
                )

            # Show migration output if verbose
            if result.stdout.strip():
                for line in result.stdout.strip().split('\n'):
                    print(f"  {line}")

            return True, "✓ Migrations applied"

        except subprocess.TimeoutExpired:
            return False, (
                f"✗ Migration timed out\n"
                f"  Location: run_migrations() in database_manager.py\n"
                f"  Issue: alembic upgrade head took longer than 120 seconds"
            )
        except Exception as e:
            return False, (
                f"✗ Migration failed: {str(e)}\n"
                f"  Location: run_migrations() in database_manager.py"
            )

    async def clear_alembic_version(self) -> Tuple[bool, str]:
        """
        Clear the alembic_version table.

        Use this when the table contains an invalid/placeholder version that
        blocks alembic operations. After clearing, you can stamp or upgrade.

        Returns:
            (success: bool, message: str)
        """
        try:
            engine = create_async_engine(self.database_url, echo=False)
            async with engine.begin() as conn:
                # Check if alembic_version table exists
                result = await conn.execute(text("""
                    SELECT EXISTS (
                        SELECT FROM information_schema.tables
                        WHERE table_name = 'alembic_version'
                    )
                """))
                exists = result.scalar()

                if exists:
                    # Clear the table
                    await conn.execute(text("DELETE FROM alembic_version"))
                    print("  Cleared invalid alembic_version entries")

            await engine.dispose()
            return True, "✓ Alembic version cleared"

        except Exception as e:
            return False, (
                f"✗ Failed to clear alembic_version: {str(e)}\n"
                f"  Location: clear_alembic_version() in database_manager.py"
            )

    async def stamp_head(self) -> Tuple[bool, str]:
        """
        Stamp database with latest migration version without running migrations.

        Use this when tables already exist (created by SQLAlchemy models) but
        alembic_version is not set. This tells alembic "the database is already
        at the latest version" without actually running any migration scripts.

        If alembic_version contains an invalid placeholder, it will be cleared first.

        Returns:
            (success: bool, message: str)
        """
        try:
            print("Stamping database with head version...")

            # First, clear any invalid placeholder versions that block alembic
            await self.clear_alembic_version()

            # Set DATABASE_URL environment variable to ensure alembic uses test database
            env = os.environ.copy()
            env['DATABASE_URL'] = self.database_url

            result = subprocess.run(
                [self.venv_python, "-m", "alembic", "stamp", "head"],
                cwd=str(self.backend_path),
                capture_output=True,
                text=True,
                timeout=30,
                env=env
            )

            if result.returncode != 0:
                return False, (
                    f"✗ Stamp failed: {result.stderr.strip()}\n"
                    f"  Location: stamp_head() in database_manager.py\n"
                    f"  Command: {self.venv_python} -m alembic stamp head\n"
                    f"  Working directory: {self.backend_path}"
                )

            # Show stamp output if verbose
            if result.stdout.strip():
                for line in result.stdout.strip().split('\n'):
                    print(f"  {line}")

            return True, "✓ Database stamped with head version"

        except subprocess.TimeoutExpired:
            return False, (
                f"✗ Stamp timed out\n"
                f"  Location: stamp_head() in database_manager.py\n"
                f"  Issue: alembic stamp head took longer than 30 seconds"
            )
        except Exception as e:
            return False, (
                f"✗ Stamp failed: {str(e)}\n"
                f"  Location: stamp_head() in database_manager.py"
            )

    async def get_status(self) -> Dict[str, Tuple[bool, str]]:
        """
        Get comprehensive database status.

        Returns:
            Status dictionary with all checks and overall health
        """
        status = {
            "connection": await self.verify_connection(),
            "migrations": await self.verify_migrations(),
            "tables": await self.verify_tables_exist(),
        }

        # Overall health: all checks must pass
        all_ok = all(success for success, _ in status.values())
        status["healthy"] = (all_ok, "All checks passed" if all_ok else "Some checks failed")

        return status

    async def initialize_for_tests(self) -> None:
        """
        Initialize database engine for test session.
        Should be called once at session start.
        """
        self.engine = create_async_engine(
            self.database_url,
            echo=False,
            pool_size=20,  # Support parallel tests
            max_overflow=10,
            pool_pre_ping=True  # Verify connections before use
        )

        self.session_factory = sessionmaker(
            self.engine,
            class_=AsyncSession,
            expire_on_commit=False
        )

        print("✓ Test database engine initialized")

    async def get_session(self) -> AsyncSession:
        """
        Get a new database session for testing.

        Returns:
            AsyncSession instance

        Raises:
            RuntimeError: If database not initialized
        """
        if not self.session_factory:
            raise RuntimeError(
                "Database not initialized. Call initialize_for_tests() first."
            )

        return self.session_factory()

    async def cleanup(self) -> None:
        """Cleanup database engine after test session"""
        if self.engine:
            await self.engine.dispose()
            print("✓ Test database engine cleaned up")

    def _sanitize_url(self, url: str) -> str:
        """Remove password from URL for display"""
        if '@' in url and ':' in url:
            # postgresql+asyncpg://user:password@host/db
            parts = url.split('@')
            if len(parts) == 2:
                user_parts = parts[0].split(':')
                if len(user_parts) >= 2:
                    return f"{user_parts[0]}:****@{parts[1]}"
        return url

    def _extract_revision(self, output: str) -> Optional[str]:
        """
        Extract revision ID from alembic output.

        Handles formats like:
        - "abc123 (head)"
        - "abc123"
        - "abc123def456 (head)"
        """
        if not output:
            return None

        # Take first line, split by whitespace, get first token
        line = output.split('\n')[0].strip()
        if not line:
            return None

        # Extract revision (first word, first 12 chars for consistency)
        revision = line.split()[0][:12]
        return revision if revision else None


# Global instance for easy access
_db_manager: Optional[TestDatabaseManager] = None


def get_test_db_manager(database_url: str = None, backend_path: Path = None) -> TestDatabaseManager:
    """
    Get global test database manager instance.

    Args:
        database_url: Database URL (required on first call)
        backend_path: Backend directory path (required on first call)

    Returns:
        TestDatabaseManager instance
    """
    global _db_manager

    if _db_manager is None:
        if database_url is None or backend_path is None:
            raise RuntimeError(
                "database_url and backend_path required on first call to get_test_db_manager()"
            )
        _db_manager = TestDatabaseManager(database_url, backend_path)

    return _db_manager
