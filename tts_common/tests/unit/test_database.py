"""
Unit tests for Database module.

Tests database initialization, URL sanitization, and error handling.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from tts_common.db.database import Database


class TestDatabaseInit:
    """Tests for Database initialization."""

    def test_database_init(self) -> None:
        """Test database initialization stores URL."""
        db = Database("postgresql://user:pass@localhost/test")
        assert db.pool is None
        assert db.database_url == "postgresql://user:pass@localhost/test"

    def test_database_init_no_pool(self) -> None:
        """Test database pool is None after init."""
        db = Database("postgresql://localhost/test")
        assert db.pool is None


class TestSanitizeUrl:
    """Tests for URL sanitization."""

    def test_sanitize_url_hides_password(self) -> None:
        """Test password is hidden in sanitized URL."""
        db = Database("postgresql://user:secret@localhost/test")
        sanitized = db._sanitize_url(db.database_url)
        assert "secret" not in sanitized
        assert "***" in sanitized

    def test_sanitize_url_without_password(self) -> None:
        """Test URL without password remains unchanged."""
        db = Database("postgresql://localhost/test")
        sanitized = db._sanitize_url(db.database_url)
        assert sanitized == "postgresql://localhost/test"

    def test_sanitize_url_with_port(self) -> None:
        """Test URL with port is sanitized correctly."""
        db = Database("postgresql://user:secret@localhost:5432/test")
        sanitized = db._sanitize_url(db.database_url)
        assert "secret" not in sanitized
        assert "***" in sanitized
        assert "5432" in sanitized


class TestExecuteNotConnected:
    """Tests for execute when not connected."""

    @pytest.mark.asyncio
    async def test_execute_not_connected_raises(self) -> None:
        """Test execute raises RuntimeError when not connected."""
        db = Database("postgresql://localhost/test")
        with pytest.raises(RuntimeError, match="not connected"):
            await db.execute("SELECT 1")

    @pytest.mark.asyncio
    async def test_fetchrow_not_connected_raises(self) -> None:
        """Test fetchrow raises RuntimeError when not connected."""
        db = Database("postgresql://localhost/test")
        with pytest.raises(RuntimeError, match="not connected"):
            await db.fetchrow("SELECT 1")

    @pytest.mark.asyncio
    async def test_fetchval_not_connected_raises(self) -> None:
        """Test fetchval raises RuntimeError when not connected."""
        db = Database("postgresql://localhost/test")
        with pytest.raises(RuntimeError, match="not connected"):
            await db.fetchval("SELECT 1")

    @pytest.mark.asyncio
    async def test_fetch_not_connected_raises(self) -> None:
        """Test fetch raises RuntimeError when not connected."""
        db = Database("postgresql://localhost/test")
        with pytest.raises(RuntimeError, match="not connected"):
            await db.fetch("SELECT 1")


class TestCheckConnection:
    """Tests for connection checking."""

    @pytest.mark.asyncio
    async def test_check_connection_not_connected(self) -> None:
        """Test check_connection returns False when not connected."""
        db = Database("postgresql://localhost/test")
        result = await db.check_connection()
        assert result is False

    @pytest.mark.asyncio
    async def test_check_connection_when_connected(self) -> None:
        """Test check_connection returns True when connected."""
        db = Database("postgresql://localhost/test")

        # Mock the pool
        mock_conn = AsyncMock()
        mock_conn.fetchval = AsyncMock(return_value=1)

        mock_pool = MagicMock()
        mock_pool.acquire = MagicMock(return_value=AsyncMock(__aenter__=AsyncMock(return_value=mock_conn), __aexit__=AsyncMock()))

        db.pool = mock_pool

        # Create a proper async context manager
        async def async_acquire():
            return mock_conn

        class MockAcquire:
            async def __aenter__(self):
                return mock_conn
            async def __aexit__(self, *args):
                pass

        db.pool.acquire = lambda: MockAcquire()

        result = await db.check_connection()
        assert result is True


class TestTransactionNotConnected:
    """Tests for transaction when not connected."""

    @pytest.mark.asyncio
    async def test_transaction_not_connected_raises(self) -> None:
        """Test transaction raises RuntimeError when not connected."""
        db = Database("postgresql://localhost/test")
        with pytest.raises(RuntimeError, match="not connected"):
            async with db.transaction():
                pass


class TestClose:
    """Tests for database close."""

    @pytest.mark.asyncio
    async def test_close_when_not_connected(self) -> None:
        """Test close does nothing when pool is None."""
        db = Database("postgresql://localhost/test")
        # Should not raise
        await db.close()

    @pytest.mark.asyncio
    async def test_close_when_connected(self) -> None:
        """Test close calls pool.close()."""
        db = Database("postgresql://localhost/test")
        mock_pool = AsyncMock()
        db.pool = mock_pool

        await db.close()
        mock_pool.close.assert_called_once()


class MockAsyncContextManager:
    """Helper class for creating async context managers in tests."""

    def __init__(self, conn: AsyncMock) -> None:
        self.conn = conn

    async def __aenter__(self) -> AsyncMock:
        return self.conn

    async def __aexit__(self, *args: object) -> None:
        pass


class MockTransaction:
    """Mock transaction context manager."""

    async def __aenter__(self) -> None:
        pass

    async def __aexit__(self, *args: object) -> None:
        pass


class TestExecuteWhenConnected:
    """Tests for execute when connected."""

    @pytest.mark.asyncio
    async def test_execute_success(self) -> None:
        """Test execute returns status when successful."""
        db = Database("postgresql://localhost/test")

        mock_conn = AsyncMock()
        mock_conn.execute = AsyncMock(return_value="UPDATE 1")

        db.pool = MagicMock()
        db.pool.acquire = lambda: MockAsyncContextManager(mock_conn)

        result = await db.execute("UPDATE users SET name = $1", "test")
        assert result == "UPDATE 1"
        mock_conn.execute.assert_called_once()

    @pytest.mark.asyncio
    async def test_execute_logs_on_error(self) -> None:
        """Test execute logs error on failure."""
        db = Database("postgresql://localhost/test")

        mock_conn = AsyncMock()
        mock_conn.execute = AsyncMock(side_effect=Exception("Connection lost"))

        db.pool = MagicMock()
        db.pool.acquire = lambda: MockAsyncContextManager(mock_conn)

        with pytest.raises(Exception, match="Connection lost"):
            await db.execute("UPDATE users SET name = $1", "test")


class TestFetchrowWhenConnected:
    """Tests for fetchrow when connected."""

    @pytest.mark.asyncio
    async def test_fetchrow_returns_dict(self) -> None:
        """Test fetchrow returns dict when row found."""
        db = Database("postgresql://localhost/test")

        # Create a mock record that behaves like asyncpg.Record
        mock_record = MagicMock()
        mock_record.__iter__ = lambda self: iter([("id", 1), ("name", "test")])
        mock_record.keys = lambda: ["id", "name"]
        mock_record.values = lambda: [1, "test"]
        mock_record.__getitem__ = lambda self, key: {"id": 1, "name": "test"}[key]

        mock_conn = AsyncMock()
        mock_conn.fetchrow = AsyncMock(return_value=mock_record)

        db.pool = MagicMock()
        db.pool.acquire = lambda: MockAsyncContextManager(mock_conn)

        result = await db.fetchrow("SELECT * FROM users WHERE id = $1", 1)
        assert result is not None
        mock_conn.fetchrow.assert_called_once()

    @pytest.mark.asyncio
    async def test_fetchrow_returns_none_when_no_row(self) -> None:
        """Test fetchrow returns None when no row found."""
        db = Database("postgresql://localhost/test")

        mock_conn = AsyncMock()
        mock_conn.fetchrow = AsyncMock(return_value=None)

        db.pool = MagicMock()
        db.pool.acquire = lambda: MockAsyncContextManager(mock_conn)

        result = await db.fetchrow("SELECT * FROM users WHERE id = $1", 999)
        assert result is None

    @pytest.mark.asyncio
    async def test_fetchrow_logs_on_error(self) -> None:
        """Test fetchrow logs error on failure."""
        db = Database("postgresql://localhost/test")

        mock_conn = AsyncMock()
        mock_conn.fetchrow = AsyncMock(side_effect=Exception("Query failed"))

        db.pool = MagicMock()
        db.pool.acquire = lambda: MockAsyncContextManager(mock_conn)

        with pytest.raises(Exception, match="Query failed"):
            await db.fetchrow("SELECT * FROM users WHERE id = $1", 1)


class TestFetchvalWhenConnected:
    """Tests for fetchval when connected."""

    @pytest.mark.asyncio
    async def test_fetchval_returns_value(self) -> None:
        """Test fetchval returns single value."""
        db = Database("postgresql://localhost/test")

        mock_conn = AsyncMock()
        mock_conn.fetchval = AsyncMock(return_value=42)

        db.pool = MagicMock()
        db.pool.acquire = lambda: MockAsyncContextManager(mock_conn)

        result = await db.fetchval("SELECT COUNT(*) FROM users")
        assert result == 42

    @pytest.mark.asyncio
    async def test_fetchval_logs_on_error(self) -> None:
        """Test fetchval logs error on failure."""
        db = Database("postgresql://localhost/test")

        mock_conn = AsyncMock()
        mock_conn.fetchval = AsyncMock(side_effect=Exception("Query failed"))

        db.pool = MagicMock()
        db.pool.acquire = lambda: MockAsyncContextManager(mock_conn)

        with pytest.raises(Exception, match="Query failed"):
            await db.fetchval("SELECT COUNT(*) FROM users")


class TestFetchWhenConnected:
    """Tests for fetch when connected."""

    @pytest.mark.asyncio
    async def test_fetch_returns_list_of_dicts(self) -> None:
        """Test fetch returns list of dicts."""
        db = Database("postgresql://localhost/test")

        # Create mock records
        mock_record1 = MagicMock()
        mock_record1.__iter__ = lambda self: iter([("id", 1)])
        mock_record2 = MagicMock()
        mock_record2.__iter__ = lambda self: iter([("id", 2)])

        mock_conn = AsyncMock()
        mock_conn.fetch = AsyncMock(return_value=[mock_record1, mock_record2])

        db.pool = MagicMock()
        db.pool.acquire = lambda: MockAsyncContextManager(mock_conn)

        result = await db.fetch("SELECT id FROM users")
        assert len(result) == 2

    @pytest.mark.asyncio
    async def test_fetch_returns_empty_list(self) -> None:
        """Test fetch returns empty list when no rows."""
        db = Database("postgresql://localhost/test")

        mock_conn = AsyncMock()
        mock_conn.fetch = AsyncMock(return_value=[])

        db.pool = MagicMock()
        db.pool.acquire = lambda: MockAsyncContextManager(mock_conn)

        result = await db.fetch("SELECT id FROM users WHERE id < 0")
        assert result == []

    @pytest.mark.asyncio
    async def test_fetch_logs_on_error(self) -> None:
        """Test fetch logs error on failure."""
        db = Database("postgresql://localhost/test")

        mock_conn = AsyncMock()
        mock_conn.fetch = AsyncMock(side_effect=Exception("Query failed"))

        db.pool = MagicMock()
        db.pool.acquire = lambda: MockAsyncContextManager(mock_conn)

        with pytest.raises(Exception, match="Query failed"):
            await db.fetch("SELECT * FROM users")


class TestTransactionWhenConnected:
    """Tests for transaction when connected."""

    @pytest.mark.asyncio
    async def test_transaction_yields_connection(self) -> None:
        """Test transaction yields connection."""
        db = Database("postgresql://localhost/test")

        mock_conn = AsyncMock()
        mock_conn.transaction = lambda: MockTransaction()

        class MockAcquireWithTransaction:
            async def __aenter__(self):
                return mock_conn
            async def __aexit__(self, *args):
                pass

        db.pool = MagicMock()
        db.pool.acquire = lambda: MockAcquireWithTransaction()

        async with db.transaction() as conn:
            assert conn is mock_conn


class TestCheckConnectionError:
    """Tests for check_connection error handling."""

    @pytest.mark.asyncio
    async def test_check_connection_returns_false_on_error(self) -> None:
        """Test check_connection returns False on error."""
        db = Database("postgresql://localhost/test")

        mock_conn = AsyncMock()
        mock_conn.fetchval = AsyncMock(side_effect=Exception("Connection lost"))

        db.pool = MagicMock()
        db.pool.acquire = lambda: MockAsyncContextManager(mock_conn)

        result = await db.check_connection()
        assert result is False
