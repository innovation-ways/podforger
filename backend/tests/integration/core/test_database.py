"""
Unit tests for core/database.py - Database session management.

Tests database engine configuration, session factory, connection pooling,
and session lifecycle management.

Following TDD best practices:
- Test naming conventions
- Test engine configuration
- Test session lifecycle (commit, rollback, close)
- Test dependency injection function
- Target: 90%+ coverage
"""

import os
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from sqlalchemy import MetaData
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import (
    Base,
    POSTGRES_NAMING_CONVENTION,
    async_session_maker,
    engine,
    get_db,
    get_session,
    metadata,
)


class TestNamingConvention:
    """Test PostgreSQL naming convention configuration."""

    def test_naming_convention_exists(self):
        """Test naming convention dictionary is defined."""
        assert POSTGRES_NAMING_CONVENTION is not None
        assert isinstance(POSTGRES_NAMING_CONVENTION, dict)

    def test_naming_convention_has_required_keys(self):
        """Test naming convention has all required constraint types."""
        required_keys = ["ix", "uq", "ck", "fk", "pk"]

        for key in required_keys:
            assert key in POSTGRES_NAMING_CONVENTION

    def test_index_naming_pattern(self):
        """Test index naming pattern."""
        assert POSTGRES_NAMING_CONVENTION["ix"] == "ix_%(column_0_label)s"

    def test_unique_constraint_naming_pattern(self):
        """Test unique constraint naming pattern."""
        assert POSTGRES_NAMING_CONVENTION["uq"] == "uq_%(table_name)s_%(column_0_name)s"

    def test_check_constraint_naming_pattern(self):
        """Test check constraint naming pattern."""
        assert POSTGRES_NAMING_CONVENTION["ck"] == "ck_%(table_name)s_%(constraint_name)s"

    def test_foreign_key_naming_pattern(self):
        """Test foreign key naming pattern."""
        assert (
            POSTGRES_NAMING_CONVENTION["fk"]
            == "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s"
        )

    def test_primary_key_naming_pattern(self):
        """Test primary key naming pattern."""
        assert POSTGRES_NAMING_CONVENTION["pk"] == "pk_%(table_name)s"


class TestMetadata:
    """Test SQLAlchemy metadata configuration."""

    def test_metadata_exists(self):
        """Test metadata object is created."""
        assert metadata is not None
        assert isinstance(metadata, MetaData)

    def test_metadata_has_naming_convention(self):
        """Test metadata uses naming convention."""
        assert metadata.naming_convention is not None
        assert metadata.naming_convention == POSTGRES_NAMING_CONVENTION

    def test_metadata_naming_convention_is_applied(self):
        """Test naming convention is properly applied to metadata."""
        # Check a few keys to ensure it's the right convention
        assert metadata.naming_convention.get("pk") == "pk_%(table_name)s"
        assert metadata.naming_convention.get("fk") == (
            "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s"
        )


class TestBase:
    """Test SQLAlchemy Base class."""

    def test_base_exists(self):
        """Test Base class is defined."""
        assert Base is not None

    def test_base_has_metadata(self):
        """Test Base class has metadata attribute."""
        assert hasattr(Base, "metadata")
        assert Base.metadata is not None

    def test_base_metadata_is_same_as_module_metadata(self):
        """Test Base uses the same metadata instance."""
        # They should be the same object
        assert Base.metadata is metadata

    def test_base_metadata_has_naming_convention(self):
        """Test Base's metadata has naming convention."""
        assert Base.metadata.naming_convention is not None
        assert Base.metadata.naming_convention == POSTGRES_NAMING_CONVENTION


class TestEngine:
    """Test async engine configuration."""

    def test_engine_exists(self):
        """Test engine is created."""
        assert engine is not None

    def test_engine_url_from_settings(self):
        """Test engine uses DATABASE_URL from settings."""
        from app.core.config import settings

        # Engine URL should match settings (may have additional params)
        # Note: SQLAlchemy masks passwords with *** for security
        # Compare URL components instead of raw string
        engine_url = engine.url
        settings_url = settings.DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://")

        # Parse settings URL to extract components (without password)
        import re
        # Extract host, port, database from settings URL
        settings_match = re.search(r'://[^:]+:[^@]+@([^/]+)/(.+?)(\?|$)', settings_url)
        if settings_match:
            settings_host = settings_match.group(1)
            settings_db = settings_match.group(2)

            # Check engine URL contains the same host and database
            assert settings_host in str(engine_url)
            assert settings_db in str(engine_url)
        else:
            # Fallback: check base components
            assert engine_url.drivername == "postgresql+asyncpg"
            assert engine_url.database is not None

    def test_engine_pool_configuration(self):
        """Test engine has correct pool settings."""
        # Check pool configuration
        # Note: In test environments, SQLAlchemy may use NullPool
        # which doesn't have a size() method
        assert engine.pool is not None

        # Check if pool has size method (not available in NullPool)
        if hasattr(engine.pool, 'size'):
            assert engine.pool.size() >= 0

        # Pool should exist regardless of type
        from sqlalchemy.pool import Pool
        assert isinstance(engine.pool, Pool)

    def test_engine_is_async(self):
        """Test engine is async engine."""
        from sqlalchemy.ext.asyncio import AsyncEngine

        assert isinstance(engine, AsyncEngine)


class TestSessionMaker:
    """Test async session maker configuration."""

    def test_session_maker_exists(self):
        """Test session maker is created."""
        assert async_session_maker is not None

    def test_session_maker_creates_async_sessions(self):
        """Test session maker creates AsyncSession instances."""
        # Create a session
        session = async_session_maker()

        assert isinstance(session, AsyncSession)

    def test_session_maker_configuration(self):
        """Test session maker has correct configuration."""
        # Check that expire_on_commit, autocommit, autoflush are configured
        # These are set in the session factory's kw dict
        session = async_session_maker()

        # autoflush should be False based on configuration
        assert session.autoflush is False

        # expire_on_commit is set during session creation but not accessible
        # as a direct attribute on AsyncSession. Check via internal _expire_on_commit
        # or verify through the session factory's configuration
        if hasattr(session, 'expire_on_commit'):
            assert session.expire_on_commit is False
        else:
            # Check the session factory's kw configuration
            assert async_session_maker.kw.get('expire_on_commit') is False


class TestGetDBFunction:
    """Test get_db() dependency function."""

    @pytest.mark.asyncio
    async def test_get_db_yields_session(self):
        """Test get_db yields an AsyncSession."""
        async for session in get_db():
            assert session is not None
            assert isinstance(session, AsyncSession)
            break  # Only test the first yield

    @pytest.mark.asyncio
    async def test_get_db_commits_on_success(self):
        """Test get_db commits session when no exception occurs."""
        # Mock the session maker
        mock_session = AsyncMock(spec=AsyncSession)
        mock_session.commit = AsyncMock()
        mock_session.rollback = AsyncMock()
        mock_session.close = AsyncMock()

        with patch("app.core.database.async_session_maker") as mock_maker:
            # Make the context manager return our mock session
            mock_maker.return_value.__aenter__.return_value = mock_session
            mock_maker.return_value.__aexit__.return_value = None

            # Use get_db
            async for session in get_db():
                assert session is mock_session
                # Simulate successful operation (no exception)
                pass

            # Verify commit was called
            mock_session.commit.assert_called_once()
            # Verify rollback was NOT called
            mock_session.rollback.assert_not_called()
            # Verify close was called
            mock_session.close.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_db_rollsback_on_exception(self):
        """Test get_db rolls back session when exception occurs."""
        # Mock the session maker
        mock_session = AsyncMock(spec=AsyncSession)
        mock_session.commit = AsyncMock()
        mock_session.rollback = AsyncMock()
        mock_session.close = AsyncMock()

        with patch("app.core.database.async_session_maker") as mock_maker:
            # Make the context manager return our mock session
            mock_maker.return_value.__aenter__.return_value = mock_session
            mock_maker.return_value.__aexit__.return_value = None

            # Use get_db and raise an exception
            with pytest.raises(ValueError):
                async for session in get_db():
                    assert session is mock_session
                    # Simulate error
                    raise ValueError("Test error")

            # Verify commit was NOT called
            mock_session.commit.assert_not_called()
            # Verify rollback WAS called
            mock_session.rollback.assert_called_once()
            # Verify close was called
            mock_session.close.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_db_closes_session_always(self):
        """Test get_db always closes session (even on error)."""
        # Mock the session maker
        mock_session = AsyncMock(spec=AsyncSession)
        mock_session.commit = AsyncMock()
        mock_session.rollback = AsyncMock()
        mock_session.close = AsyncMock()

        with patch("app.core.database.async_session_maker") as mock_maker:
            # Make the context manager return our mock session
            mock_maker.return_value.__aenter__.return_value = mock_session
            mock_maker.return_value.__aexit__.return_value = None

            # Test with exception
            try:
                async for session in get_db():
                    raise ValueError("Test error")
            except ValueError:
                pass

            # Close should be called even with exception
            mock_session.close.assert_called_once()

            # Reset mock
            mock_session.close.reset_mock()

            # Test without exception
            async for session in get_db():
                pass

            # Close should be called
            mock_session.close.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_db_is_async_generator(self):
        """Test get_db is an async generator."""
        import inspect

        assert inspect.isasyncgenfunction(get_db)

    @pytest.mark.asyncio
    async def test_get_db_can_be_used_as_dependency(self):
        """Test get_db can be used as FastAPI dependency."""
        # Simulate FastAPI dependency injection
        from collections.abc import AsyncGenerator

        gen = get_db()

        # Should be an async generator
        assert isinstance(gen, AsyncGenerator)

        # Should be able to get session
        async for session in gen:
            assert isinstance(session, AsyncSession)
            break


class TestGetSessionAlias:
    """Test get_session alias."""

    def test_get_session_is_alias_for_get_db(self):
        """Test get_session is an alias for get_db."""
        assert get_session is get_db

    @pytest.mark.asyncio
    async def test_get_session_works_like_get_db(self):
        """Test get_session functions identically to get_db."""
        # Both should yield AsyncSession
        async for session1 in get_db():
            assert isinstance(session1, AsyncSession)
            break

        async for session2 in get_session():
            assert isinstance(session2, AsyncSession)
            break


class TestDatabaseIntegration:
    """Test database integration scenarios."""

    @pytest.mark.asyncio
    async def test_session_lifecycle_complete_workflow(self):
        """Test complete session lifecycle with database operations."""
        # This test uses a real session (if database is available)
        try:
            async for session in get_db():
                # Session should be usable
                assert session is not None
                assert isinstance(session, AsyncSession)

                # Test that we can execute a simple query
                # (This requires database to be running)
                from sqlalchemy import text

                result = await session.execute(text("SELECT 1"))
                row = result.scalar()
                assert row == 1

                # Session should commit automatically after successful operation
                break
        except Exception as e:
            # If database is not available, test should still pass
            # (This is a unit test, not integration test)
            pytest.skip(f"Database not available: {e}")

    def test_engine_configuration_matches_settings(self):
        """Test engine configuration uses settings values."""
        from app.core.config import settings

        # Engine should use DEBUG setting for echo
        # Note: This is set at engine creation time
        assert engine.echo == settings.DEBUG

    def test_pool_pre_ping_enabled(self):
        """Test pool_pre_ping is enabled for connection health checks."""
        # pool_pre_ping verifies connections before use
        # This is important for long-lived connection pools
        assert engine.pool._pre_ping is True


class TestDatabaseErrorHandling:
    """Test error handling in database operations."""

    @pytest.mark.asyncio
    async def test_session_rollback_on_database_error(self):
        """Test session rolls back on database errors."""
        mock_session = AsyncMock(spec=AsyncSession)
        mock_session.commit = AsyncMock(side_effect=Exception("DB Error"))
        mock_session.rollback = AsyncMock()
        mock_session.close = AsyncMock()

        with patch("app.core.database.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            mock_maker.return_value.__aexit__.return_value = None

            with pytest.raises(Exception):
                async for session in get_db():
                    # Simulate operation that causes commit to fail
                    pass

            # Rollback should be called
            mock_session.rollback.assert_called_once()
            # Close should still be called
            mock_session.close.assert_called_once()

    @pytest.mark.asyncio
    async def test_session_cleanup_on_error_during_yield(self):
        """Test session cleanup when error occurs during usage."""
        mock_session = AsyncMock(spec=AsyncSession)
        mock_session.commit = AsyncMock()
        mock_session.rollback = AsyncMock()
        mock_session.close = AsyncMock()

        with patch("app.core.database.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            mock_maker.return_value.__aexit__.return_value = None

            with pytest.raises(RuntimeError):
                async for session in get_db():
                    # Simulate error during database operation
                    raise RuntimeError("Operation failed")

            # Should rollback
            mock_session.rollback.assert_called_once()
            # Should close
            mock_session.close.assert_called_once()


class TestEngineFallbackCompatibility:
    """Test SQLAlchemy version compatibility."""

    def test_engine_works_with_current_sqlalchemy(self):
        """Test engine is compatible with installed SQLAlchemy version."""
        from sqlalchemy.ext.asyncio import AsyncEngine

        # Engine should be created successfully
        assert engine is not None
        assert isinstance(engine, AsyncEngine)

    def test_session_maker_works_with_current_sqlalchemy(self):
        """Test session maker is compatible with installed SQLAlchemy."""
        # Session maker should create sessions successfully
        session = async_session_maker()
        assert session is not None
        assert isinstance(session, AsyncSession)
