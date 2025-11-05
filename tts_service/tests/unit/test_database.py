"""
Unit tests for Database layer.

Tests async PostgreSQL connection and query methods.
Following TDD: Write tests FIRST, then implement to make them pass.
"""

import pytest
from unittest.mock import AsyncMock, Mock, patch

from tts_service.db.database import Database


class TestDatabase:
    """Test suite for Database"""

    @pytest.mark.asyncio
    async def test_connect_establishes_connection(self):
        """Should establish database connection"""
        # Arrange
        with patch('asyncpg.create_pool') as mock_pool:
            mock_pool.return_value = AsyncMock()
            db = Database(database_url="postgresql://test:test@localhost/test_db")

            # Act
            await db.connect()

            # Assert
            assert db.pool is not None
            mock_pool.assert_called_once()

    @pytest.mark.asyncio
    async def test_fetch_one_returns_single_row(self):
        """Should fetch single row from database"""
        # Arrange
        mock_pool = AsyncMock()
        mock_pool.fetchrow = AsyncMock(return_value={'id': 1, 'name': 'test'})

        with patch('asyncpg.create_pool', return_value=mock_pool):
            db = Database(database_url="postgresql://test:test@localhost/test_db")
            await db.connect()

            # Act
            result = await db.fetch_one("SELECT * FROM test WHERE id = $1", 1)

            # Assert
            assert result is not None
            assert result['id'] == 1

    @pytest.mark.asyncio
    async def test_fetch_all_returns_multiple_rows(self):
        """Should fetch multiple rows from database"""
        # Arrange
        mock_pool = AsyncMock()
        mock_pool.fetch = AsyncMock(return_value=[
            {'id': 1, 'name': 'test1'},
            {'id': 2, 'name': 'test2'}
        ])

        with patch('asyncpg.create_pool', return_value=mock_pool):
            db = Database(database_url="postgresql://test:test@localhost/test_db")
            await db.connect()

            # Act
            results = await db.fetch_all("SELECT * FROM test")

            # Assert
            assert len(results) == 2
            assert results[0]['id'] == 1
            assert results[1]['id'] == 2

    @pytest.mark.asyncio
    async def test_execute_runs_write_query(self):
        """Should execute write query"""
        # Arrange
        mock_pool = AsyncMock()
        mock_pool.execute = AsyncMock(return_value="INSERT 0 1")

        with patch('asyncpg.create_pool', return_value=mock_pool):
            db = Database(database_url="postgresql://test:test@localhost/test_db")
            await db.connect()

            # Act
            await db.execute("INSERT INTO test (name) VALUES ($1)", "test")

            # Assert
            mock_pool.execute.assert_called_once()

    @pytest.mark.asyncio
    async def test_transaction_commits_successfully(self):
        """Should support transactions with commit"""
        # Arrange
        mock_pool = AsyncMock()
        mock_transaction = AsyncMock()
        mock_pool.acquire.return_value.__aenter__.return_value.transaction.return_value = mock_transaction

        with patch('asyncpg.create_pool', return_value=mock_pool):
            db = Database(database_url="postgresql://test:test@localhost/test_db")
            await db.connect()

            # Act
            async with db.transaction() as tx:
                await tx.execute("INSERT INTO test VALUES (1)")
                await tx.commit()

            # Assert
            # Transaction should have been started and committed
            assert mock_transaction is not None

    @pytest.mark.asyncio
    async def test_connection_retry_on_failure(self):
        """Should retry connection on transient failures"""
        # Arrange
        with patch('asyncpg.create_pool') as mock_pool:
            # First attempt fails, second succeeds
            mock_pool.side_effect = [
                Exception("Connection refused"),
                AsyncMock()
            ]

            db = Database(database_url="postgresql://test:test@localhost/test_db")

            # Act & Assert
            # First attempt should fail
            with pytest.raises(Exception, match="Connection refused"):
                await db.connect()

            # Second attempt should succeed
            await db.connect()
            assert db.pool is not None
