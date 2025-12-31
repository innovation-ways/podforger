"""
Database configuration and session management.

Provides async SQLAlchemy engine and session factory for the application.
"""

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

try:
    from sqlalchemy.ext.asyncio import async_sessionmaker
except ImportError:
    # Fallback for SQLAlchemy < 2.0
    from sqlalchemy.orm import sessionmaker as async_sessionmaker

from sqlalchemy import MetaData

from app.core.config import settings

# PostgreSQL naming convention for constraints
# This ensures consistent constraint names across migrations
POSTGRES_NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

metadata = MetaData(naming_convention=POSTGRES_NAMING_CONVENTION)

# Try SQLAlchemy 2.0 DeclarativeBase, fallback to 1.4
try:
    from sqlalchemy.orm import DeclarativeBase

    class Base(DeclarativeBase):
        """Base class for all SQLAlchemy models."""

        metadata = metadata
except ImportError:
    # SQLAlchemy 1.4 compatibility
    from sqlalchemy.ext.declarative import declarative_base

    Base = declarative_base(metadata=metadata)  # type: ignore[misc]


# Get database URL with SSL parameters (handles async driver conversion)
# SSL mode is configured via DATABASE_SSL_MODE setting
# Production enforces SSL (prefer, require, verify-ca, or verify-full)
database_url = settings.database_url_with_ssl

# Create async engine
engine = create_async_engine(
    database_url,
    echo=settings.DEBUG,  # Log SQL queries in debug mode
    pool_pre_ping=True,  # Verify connections before using
    pool_size=5,  # Number of persistent connections
    max_overflow=10,  # Max connections beyond pool_size
)

# Create async session factory
async_session_maker = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,  # Don't expire objects after commit
    autocommit=False,  # Explicit commit required
    autoflush=False,  # Explicit flush required
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Dependency for getting database session.

    Usage in FastAPI endpoints:
        async def endpoint(db: AsyncSession = Depends(get_db)):
            ...

    Yields:
        AsyncSession: Database session

    Raises:
        Exception: Database errors are raised to caller
    """
    session = async_session_maker()
    try:
        yield session
        await session.commit()
    except Exception:
        await session.rollback()
        raise
    finally:
        await session.close()


# Alias for compatibility
get_session = get_db
