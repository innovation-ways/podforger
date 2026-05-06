"""
Integration tests for Database module.

These tests require a running PostgreSQL database.
Skip if DATABASE_URL is not set.
"""

import os
import pytest

from tts_common.db.database import Database


# Skip all tests in this module if DATABASE_URL is not set
pytestmark = pytest.mark.skipif(
    not os.environ.get("DATABASE_URL"),
    reason="DATABASE_URL not set for integration tests",
)


class TestDatabaseIntegration:
    """Integration tests for Database with real PostgreSQL."""

    @pytest.fixture
    async def database(self) -> Database:
        """Create database connection for tests."""
        db = Database(os.environ["DATABASE_URL"])
        await db.connect()
        yield db
        await db.close()

    @pytest.mark.asyncio
    async def test_connect_and_check_connection(self, database: Database) -> None:
        """Test database can connect and check connection."""
        result = await database.check_connection()
        assert result is True

    @pytest.mark.asyncio
    async def test_fetchval_simple_query(self, database: Database) -> None:
        """Test fetchval with simple query."""
        result = await database.fetchval("SELECT 1")
        assert result == 1

    @pytest.mark.asyncio
    async def test_fetchrow_simple_query(self, database: Database) -> None:
        """Test fetchrow with simple query."""
        result = await database.fetchrow("SELECT 1 as value, 'hello' as text")
        assert result is not None
        assert result["value"] == 1
        assert result["text"] == "hello"

    @pytest.mark.asyncio
    async def test_fetch_simple_query(self, database: Database) -> None:
        """Test fetch with simple query."""
        result = await database.fetch("SELECT generate_series(1, 3) as num")
        assert len(result) == 3
        assert result[0]["num"] == 1
        assert result[2]["num"] == 3

    @pytest.mark.asyncio
    async def test_transaction_context_manager(self, database: Database) -> None:
        """Test transaction context manager."""
        async with database.transaction() as conn:
            # Transaction should provide a connection
            result = await conn.fetchval("SELECT 1")
            assert result == 1


class TestDatabaseConnectionFailure:
    """Tests for database connection failures."""

    @pytest.mark.asyncio
    async def test_connect_invalid_url_raises(self) -> None:
        """Test connecting with invalid URL raises error."""
        db = Database("postgresql://invalid:invalid@nonexistent:5432/invalid")
        with pytest.raises(Exception):
            await db.connect()
