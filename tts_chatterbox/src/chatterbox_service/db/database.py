"""
Async PostgreSQL database connection and query methods.

Provides connection pooling, transaction management, and query execution
with proper error handling and logging.
"""

import logging
from contextlib import asynccontextmanager
from typing import Any, AsyncIterator, Optional

import asyncpg

logger = logging.getLogger(__name__)


class Database:
    """
    Async PostgreSQL database connection manager.

    Handles connection pooling, query execution, and transaction management.
    """

    def __init__(self, database_url: str):
        """
        Initialize database connection manager.

        Args:
            database_url: PostgreSQL connection URL
        """
        self.database_url = database_url
        self.pool: Optional[asyncpg.Pool] = None

        logger.info("database_initialized", extra={"database_url": self._sanitize_url(database_url)})

    def _sanitize_url(self, url: str) -> str:
        """Sanitize database URL for logging (remove password)."""
        if "@" in url:
            parts = url.split("@")
            auth_parts = parts[0].split(":")
            if len(auth_parts) > 2:
                # Replace password with ***
                auth_parts[2] = "***"
                parts[0] = ":".join(auth_parts)
                return "@".join(parts)
        return url

    async def connect(self) -> None:
        """
        Establish database connection pool.

        Raises:
            Exception: If connection fails
        """
        logger.info("connecting_to_database")

        try:
            self.pool = await asyncpg.create_pool(
                self.database_url,
                min_size=2,
                max_size=10,
                command_timeout=60,
            )

            logger.info("database_connected")
        except Exception as e:
            logger.error("database_connection_failed", extra={"error": str(e)})
            raise

    async def close(self) -> None:
        """Close database connection pool."""
        if self.pool:
            await self.pool.close()
            logger.info("database_disconnected")

    async def execute(
        self, query: str, *args: Any, timeout: float = 30.0
    ) -> str:
        """
        Execute write query (INSERT, UPDATE, DELETE).

        Args:
            query: SQL query string
            *args: Query parameters
            timeout: Query timeout in seconds

        Returns:
            Status string from database

        Raises:
            RuntimeError: If not connected
            Exception: If query fails
        """
        if not self.pool:
            raise RuntimeError("Database not connected. Call connect() first.")

        try:
            async with self.pool.acquire() as conn:
                result = await conn.execute(query, *args, timeout=timeout)
                return result
        except Exception as e:
            logger.error("execute_failed", extra={"query": query[:100], "error": str(e)})
            raise

    async def fetchrow(
        self, query: str, *args: Any, timeout: float = 30.0
    ) -> Optional[dict]:
        """
        Fetch single row from database.

        Args:
            query: SQL query string
            *args: Query parameters
            timeout: Query timeout in seconds

        Returns:
            Dictionary representing the row, or None if no results

        Raises:
            RuntimeError: If not connected
            Exception: If query fails
        """
        if not self.pool:
            raise RuntimeError("Database not connected. Call connect() first.")

        try:
            async with self.pool.acquire() as conn:
                row = await conn.fetchrow(query, *args, timeout=timeout)
                if row:
                    return dict(row)
                return None
        except Exception as e:
            logger.error("fetchrow_failed", extra={"query": query[:100], "error": str(e)})
            raise

    async def fetchval(
        self, query: str, *args: Any, timeout: float = 30.0
    ) -> Any:
        """
        Fetch single value from database.

        Args:
            query: SQL query string
            *args: Query parameters
            timeout: Query timeout in seconds

        Returns:
            The fetched value, or None if no results

        Raises:
            RuntimeError: If not connected
            Exception: If query fails
        """
        if not self.pool:
            raise RuntimeError("Database not connected. Call connect() first.")

        try:
            async with self.pool.acquire() as conn:
                return await conn.fetchval(query, *args, timeout=timeout)
        except Exception as e:
            logger.error("fetchval_failed", extra={"query": query[:100], "error": str(e)})
            raise

    async def fetch(
        self, query: str, *args: Any, timeout: float = 30.0
    ) -> list[dict]:
        """
        Fetch multiple rows from database.

        Args:
            query: SQL query string
            *args: Query parameters
            timeout: Query timeout in seconds

        Returns:
            List of dictionaries representing rows

        Raises:
            RuntimeError: If not connected
            Exception: If query fails
        """
        if not self.pool:
            raise RuntimeError("Database not connected. Call connect() first.")

        try:
            async with self.pool.acquire() as conn:
                rows = await conn.fetch(query, *args, timeout=timeout)
                return [dict(row) for row in rows]
        except Exception as e:
            logger.error("fetch_failed", extra={"query": query[:100], "error": str(e)})
            raise

    @asynccontextmanager
    async def transaction(self) -> AsyncIterator[asyncpg.Connection]:
        """
        Get transaction context manager.

        Usage:
            async with db.transaction() as conn:
                await db.execute("INSERT INTO ...")
                await db.execute("UPDATE ...")

        Yields:
            Connection with active transaction
        """
        if not self.pool:
            raise RuntimeError("Database not connected. Call connect() first.")

        async with self.pool.acquire() as conn:
            async with conn.transaction():
                yield conn

    async def check_connection(self) -> bool:
        """
        Check if database connection is alive.

        Returns:
            True if connected, False otherwise
        """
        if not self.pool:
            return False

        try:
            async with self.pool.acquire() as conn:
                await conn.fetchval("SELECT 1")
                return True
        except Exception as e:
            logger.warning("connection_check_failed", extra={"error": str(e)})
            return False
