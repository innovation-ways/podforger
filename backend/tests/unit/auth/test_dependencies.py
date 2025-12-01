"""Unit tests for auth/dependencies.py - Authentication dependencies.

Tests FastAPI dependency functions for user database and user manager.
Target: 100% coverage of dependencies.py
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_user_db, get_user_manager
from app.auth.user_manager import UserManager


class TestGetUserDb:
    """Test get_user_db() dependency function."""

    @pytest.mark.asyncio
    async def test_get_user_db_yields_sqlalchemy_user_database(self):
        """Test get_user_db yields SQLAlchemyUserDatabase instance."""
        mock_session = AsyncMock(spec=AsyncSession)

        with patch('app.auth.dependencies.SQLAlchemyUserDatabase') as mock_db_class:
            mock_db_instance = MagicMock()
            mock_db_class.return_value = mock_db_instance

            # Get the generator
            gen = get_user_db(session=mock_session)

            # Get the yielded value
            user_db = await gen.__anext__()

            assert user_db is mock_db_instance
            mock_db_class.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_user_db_uses_user_model(self):
        """Test get_user_db uses User model."""
        mock_session = AsyncMock(spec=AsyncSession)

        with patch('app.auth.dependencies.SQLAlchemyUserDatabase') as mock_db_class:
            with patch('app.auth.dependencies.User') as mock_user_class:
                mock_db_instance = MagicMock()
                mock_db_class.return_value = mock_db_instance

                gen = get_user_db(session=mock_session)
                await gen.__anext__()

                # Verify User model was passed
                call_args = mock_db_class.call_args
                assert call_args[0][0] is mock_session
                assert call_args[0][1] is mock_user_class

    @pytest.mark.asyncio
    async def test_get_user_db_uses_provided_session(self):
        """Test get_user_db uses the provided session."""
        mock_session = AsyncMock(spec=AsyncSession)

        with patch('app.auth.dependencies.SQLAlchemyUserDatabase') as mock_db_class:
            mock_db_instance = MagicMock()
            mock_db_class.return_value = mock_db_instance

            gen = get_user_db(session=mock_session)
            await gen.__anext__()

            # Verify correct session was used
            call_args = mock_db_class.call_args
            assert call_args[0][0] is mock_session

    @pytest.mark.asyncio
    async def test_get_user_db_is_async_generator(self):
        """Test get_user_db is an async generator."""
        mock_session = AsyncMock(spec=AsyncSession)

        with patch('app.auth.dependencies.SQLAlchemyUserDatabase') as mock_db_class:
            mock_db_class.return_value = MagicMock()

            gen = get_user_db(session=mock_session)

            # Should be an async generator
            assert hasattr(gen, '__anext__')

    @pytest.mark.asyncio
    async def test_get_user_db_generator_exhausts(self):
        """Test get_user_db generator properly exhausts."""
        mock_session = AsyncMock(spec=AsyncSession)

        with patch('app.auth.dependencies.SQLAlchemyUserDatabase') as mock_db_class:
            mock_db_class.return_value = MagicMock()

            gen = get_user_db(session=mock_session)

            # Get the yielded value
            await gen.__anext__()

            # Should raise StopAsyncIteration on next call
            with pytest.raises(StopAsyncIteration):
                await gen.__anext__()


class TestGetUserManager:
    """Test get_user_manager() dependency function."""

    @pytest.mark.asyncio
    async def test_get_user_manager_yields_user_manager(self):
        """Test get_user_manager yields UserManager instance."""
        mock_user_db = MagicMock()

        with patch('app.auth.dependencies.UserManager') as mock_manager_class:
            mock_manager_instance = MagicMock(spec=UserManager)
            mock_manager_class.return_value = mock_manager_instance

            gen = get_user_manager(user_db=mock_user_db)
            manager = await gen.__anext__()

            assert manager is mock_manager_instance
            mock_manager_class.assert_called_once_with(mock_user_db)

    @pytest.mark.asyncio
    async def test_get_user_manager_uses_provided_user_db(self):
        """Test get_user_manager uses the provided user database."""
        mock_user_db = MagicMock()

        with patch('app.auth.dependencies.UserManager') as mock_manager_class:
            mock_manager_class.return_value = MagicMock(spec=UserManager)

            gen = get_user_manager(user_db=mock_user_db)
            await gen.__anext__()

            mock_manager_class.assert_called_once_with(mock_user_db)

    @pytest.mark.asyncio
    async def test_get_user_manager_is_async_generator(self):
        """Test get_user_manager is an async generator."""
        mock_user_db = MagicMock()

        with patch('app.auth.dependencies.UserManager') as mock_manager_class:
            mock_manager_class.return_value = MagicMock(spec=UserManager)

            gen = get_user_manager(user_db=mock_user_db)

            assert hasattr(gen, '__anext__')

    @pytest.mark.asyncio
    async def test_get_user_manager_generator_exhausts(self):
        """Test get_user_manager generator properly exhausts."""
        mock_user_db = MagicMock()

        with patch('app.auth.dependencies.UserManager') as mock_manager_class:
            mock_manager_class.return_value = MagicMock(spec=UserManager)

            gen = get_user_manager(user_db=mock_user_db)
            await gen.__anext__()

            with pytest.raises(StopAsyncIteration):
                await gen.__anext__()


class TestDependencyChain:
    """Test the dependency chain between get_user_db and get_user_manager."""

    @pytest.mark.asyncio
    async def test_dependency_chain_works(self):
        """Test full dependency chain from session to user manager."""
        mock_session = AsyncMock(spec=AsyncSession)

        with patch('app.auth.dependencies.SQLAlchemyUserDatabase') as mock_db_class:
            mock_user_db = MagicMock()
            mock_db_class.return_value = mock_user_db

            with patch('app.auth.dependencies.UserManager') as mock_manager_class:
                mock_manager = MagicMock(spec=UserManager)
                mock_manager_class.return_value = mock_manager

                # First, get user db
                db_gen = get_user_db(session=mock_session)
                user_db = await db_gen.__anext__()

                # Then, get user manager using the db
                manager_gen = get_user_manager(user_db=user_db)
                manager = await manager_gen.__anext__()

                assert manager is mock_manager
                mock_manager_class.assert_called_once_with(user_db)

    @pytest.mark.asyncio
    async def test_multiple_managers_get_fresh_instances(self):
        """Test multiple calls create fresh instances."""
        mock_user_db_1 = MagicMock()
        mock_user_db_2 = MagicMock()

        with patch('app.auth.dependencies.UserManager') as mock_manager_class:
            mock_manager_1 = MagicMock(spec=UserManager)
            mock_manager_2 = MagicMock(spec=UserManager)
            mock_manager_class.side_effect = [mock_manager_1, mock_manager_2]

            gen_1 = get_user_manager(user_db=mock_user_db_1)
            manager_1 = await gen_1.__anext__()

            gen_2 = get_user_manager(user_db=mock_user_db_2)
            manager_2 = await gen_2.__anext__()

            assert manager_1 is not manager_2
            assert mock_manager_class.call_count == 2
