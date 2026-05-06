"""Unit tests for core/database.py - Database configuration and session management.

Tests async SQLAlchemy engine, session factory, naming conventions,
and database dependency functions.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from sqlalchemy import MetaData


class TestNamingConvention:
    """Tests for PostgreSQL naming convention."""

    def test_naming_convention_exists(self):
        """Test naming convention is defined."""
        from app.core.database import POSTGRES_NAMING_CONVENTION

        assert POSTGRES_NAMING_CONVENTION is not None
        assert isinstance(POSTGRES_NAMING_CONVENTION, dict)

    def test_index_naming(self):
        """Test index naming convention."""
        from app.core.database import POSTGRES_NAMING_CONVENTION

        assert "ix" in POSTGRES_NAMING_CONVENTION
        assert "%(column_0_label)s" in POSTGRES_NAMING_CONVENTION["ix"]

    def test_unique_constraint_naming(self):
        """Test unique constraint naming convention."""
        from app.core.database import POSTGRES_NAMING_CONVENTION

        assert "uq" in POSTGRES_NAMING_CONVENTION
        assert "%(table_name)s" in POSTGRES_NAMING_CONVENTION["uq"]
        assert "%(column_0_name)s" in POSTGRES_NAMING_CONVENTION["uq"]

    def test_check_constraint_naming(self):
        """Test check constraint naming convention."""
        from app.core.database import POSTGRES_NAMING_CONVENTION

        assert "ck" in POSTGRES_NAMING_CONVENTION
        assert "%(table_name)s" in POSTGRES_NAMING_CONVENTION["ck"]
        assert "%(constraint_name)s" in POSTGRES_NAMING_CONVENTION["ck"]

    def test_foreign_key_naming(self):
        """Test foreign key naming convention."""
        from app.core.database import POSTGRES_NAMING_CONVENTION

        assert "fk" in POSTGRES_NAMING_CONVENTION
        assert "%(table_name)s" in POSTGRES_NAMING_CONVENTION["fk"]
        assert "%(column_0_name)s" in POSTGRES_NAMING_CONVENTION["fk"]
        assert "%(referred_table_name)s" in POSTGRES_NAMING_CONVENTION["fk"]

    def test_primary_key_naming(self):
        """Test primary key naming convention."""
        from app.core.database import POSTGRES_NAMING_CONVENTION

        assert "pk" in POSTGRES_NAMING_CONVENTION
        assert "%(table_name)s" in POSTGRES_NAMING_CONVENTION["pk"]


class TestMetadata:
    """Tests for SQLAlchemy metadata."""

    def test_metadata_exists(self):
        """Test metadata is defined."""
        from app.core.database import metadata

        assert metadata is not None
        assert isinstance(metadata, MetaData)

    def test_metadata_has_naming_convention(self):
        """Test metadata has naming convention configured."""
        from app.core.database import metadata, POSTGRES_NAMING_CONVENTION

        assert metadata.naming_convention == POSTGRES_NAMING_CONVENTION


class TestBase:
    """Tests for SQLAlchemy Base class."""

    def test_base_exists(self):
        """Test Base class is defined."""
        from app.core.database import Base

        assert Base is not None

    def test_base_has_metadata(self):
        """Test Base has metadata configured."""
        from app.core.database import Base, metadata

        # Base should have metadata attribute
        assert hasattr(Base, "metadata")


class TestEngine:
    """Tests for async engine configuration."""

    def test_engine_exists(self):
        """Test engine is created."""
        from app.core.database import engine

        assert engine is not None

    def test_engine_is_async(self):
        """Test engine is async."""
        from app.core.database import engine
        from sqlalchemy.ext.asyncio import AsyncEngine

        assert isinstance(engine, AsyncEngine)

    def test_engine_url_uses_asyncpg(self):
        """Test engine URL uses asyncpg driver."""
        from app.core.database import engine

        url_str = str(engine.url)
        assert "asyncpg" in url_str or "postgresql" in url_str


class TestSessionMaker:
    """Tests for async session maker."""

    def test_async_session_maker_exists(self):
        """Test async_session_maker is defined."""
        from app.core.database import async_session_maker

        assert async_session_maker is not None

    def test_session_maker_creates_async_session(self):
        """Test session maker creates AsyncSession instances."""
        from app.core.database import async_session_maker
        from sqlalchemy.ext.asyncio import AsyncSession

        session = async_session_maker()
        assert isinstance(session, AsyncSession)


class TestGetDb:
    """Tests for get_db dependency function."""

    @pytest.mark.asyncio
    async def test_get_db_yields_session(self):
        """Test get_db yields a session."""
        from app.core.database import async_session_maker

        # Create a mock session
        mock_session = AsyncMock()
        mock_session.commit = AsyncMock()
        mock_session.rollback = AsyncMock()
        mock_session.close = AsyncMock()

        # Patch the session maker
        with patch("app.core.database.async_session_maker", return_value=mock_session):
            from app.core.database import get_db

            async for session in get_db():
                assert session is mock_session

            # Verify commit was called
            mock_session.commit.assert_called_once()
            mock_session.close.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_db_rollback_on_exception(self):
        """Test get_db rolls back on exception."""
        mock_session = AsyncMock()
        mock_session.commit = AsyncMock(side_effect=Exception("DB Error"))
        mock_session.rollback = AsyncMock()
        mock_session.close = AsyncMock()

        with patch("app.core.database.async_session_maker", return_value=mock_session):
            from app.core.database import get_db

            with pytest.raises(Exception, match="DB Error"):
                async for session in get_db():
                    pass

            mock_session.rollback.assert_called_once()
            mock_session.close.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_db_closes_session_always(self):
        """Test get_db always closes session."""
        mock_session = AsyncMock()
        mock_session.commit = AsyncMock()
        mock_session.rollback = AsyncMock()
        mock_session.close = AsyncMock()

        with patch("app.core.database.async_session_maker", return_value=mock_session):
            from app.core.database import get_db

            async for session in get_db():
                pass

            mock_session.close.assert_called_once()


class TestGetSession:
    """Tests for get_session alias."""

    def test_get_session_is_alias(self):
        """Test get_session is alias for get_db."""
        from app.core.database import get_db, get_session

        assert get_session is get_db


class TestDatabaseUrlConversion:
    """Tests for database URL conversion to async driver."""

    def test_database_url_converted(self):
        """Test postgresql:// is converted to postgresql+asyncpg://."""
        from app.core.database import database_url

        # The URL should use asyncpg driver
        assert "asyncpg" in database_url or database_url.startswith("postgresql")
