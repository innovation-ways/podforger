"""Unit tests for auth/user_manager.py - FastAPI-Users User Manager.

Tests user lifecycle events, authentication, and password management.
Target: 80%+ coverage of user_manager.py
"""

import pytest
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch, PropertyMock
from fastapi_users.password import PasswordHelper

from app.auth.user_manager import UserManager
from app.models.user import User
from app.models.user_preference import UserPreference


class TestUserManagerInit:
    """Test UserManager initialization."""

    def test_init_sets_password_helper(self):
        """Test __init__ sets password_helper with pwd_context."""
        mock_user_db = MagicMock()

        with patch('app.auth.user_manager.pwd_context') as mock_pwd_context:
            manager = UserManager(mock_user_db)

            assert hasattr(manager, 'password_helper')
            assert isinstance(manager.password_helper, PasswordHelper)

    def test_init_sets_token_secrets(self):
        """Test __init__ sets reset_password_token_secret and verification_token_secret."""
        mock_user_db = MagicMock()

        manager = UserManager(mock_user_db)

        assert manager.reset_password_token_secret is not None
        assert manager.verification_token_secret is not None


class TestOnAfterRegister:
    """Test on_after_register() lifecycle hook."""

    @pytest.mark.asyncio
    async def test_on_after_register_creates_preferences_when_none_exist(self):
        """Test on_after_register creates default preferences for new user."""
        # Mock user
        mock_user = MagicMock(spec=User)
        mock_user.id = 1
        mock_user.user_id = 1
        mock_user.email = "test@example.com"

        # Mock user_db and session
        mock_session = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None  # No existing preferences
        mock_session.execute = AsyncMock(return_value=mock_result)
        mock_session.commit = AsyncMock()
        mock_session.refresh = AsyncMock()
        mock_session.add = MagicMock()

        mock_user_db = MagicMock()
        mock_user_db.session = mock_session

        manager = UserManager(mock_user_db)

        await manager.on_after_register(mock_user)

        # Verify preferences were added
        mock_session.add.assert_called_once()
        added_prefs = mock_session.add.call_args[0][0]
        assert isinstance(added_prefs, UserPreference)
        assert added_prefs.user_id == mock_user.id
        assert added_prefs.theme == "system"
        assert added_prefs.email_on_episode_complete is True
        assert added_prefs.email_on_episode_error is True
        assert added_prefs.email_on_podcast_invite is True
        assert added_prefs.email_weekly_digest is False
        assert added_prefs.email_marketing is False

        # Verify commit and refresh
        mock_session.commit.assert_called_once()
        mock_session.refresh.assert_called_once_with(mock_user, ["preferences"])

    @pytest.mark.asyncio
    async def test_on_after_register_skips_if_preferences_exist(self):
        """Test on_after_register skips creating preferences if they already exist."""
        # Mock user
        mock_user = MagicMock(spec=User)
        mock_user.id = 1
        mock_user.user_id = 1
        mock_user.email = "test@example.com"

        # Mock existing preferences
        existing_prefs = MagicMock(spec=UserPreference)

        # Mock user_db and session
        mock_session = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = existing_prefs  # Preferences exist
        mock_session.execute = AsyncMock(return_value=mock_result)
        mock_session.add = MagicMock()
        mock_session.commit = AsyncMock()

        mock_user_db = MagicMock()
        mock_user_db.session = mock_session

        manager = UserManager(mock_user_db)

        await manager.on_after_register(mock_user)

        # Verify preferences were NOT added
        mock_session.add.assert_not_called()
        mock_session.commit.assert_not_called()

    @pytest.mark.asyncio
    async def test_on_after_register_logs_event(self):
        """Test on_after_register logs registration event."""
        mock_user = MagicMock(spec=User)
        mock_user.id = 1
        mock_user.user_id = 1
        mock_user.email = "test@example.com"

        mock_session = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute = AsyncMock(return_value=mock_result)
        mock_session.add = MagicMock()
        mock_session.commit = AsyncMock()
        mock_session.refresh = AsyncMock()

        mock_user_db = MagicMock()
        mock_user_db.session = mock_session

        manager = UserManager(mock_user_db)

        with patch('app.auth.user_manager.logger') as mock_logger:
            await manager.on_after_register(mock_user)

            mock_logger.info.assert_called_once()
            call_args = mock_logger.info.call_args
            assert call_args[0][0] == "user_registered"
            assert call_args[1]["user_id"] == mock_user.user_id
            assert call_args[1]["email"] == mock_user.email


class TestOnAfterLogin:
    """Test on_after_login() lifecycle hook."""

    @pytest.mark.asyncio
    async def test_on_after_login_updates_last_login(self):
        """Test on_after_login updates user's last_login timestamp."""
        mock_user = MagicMock(spec=User)
        mock_user.user_id = 1
        mock_user.email = "test@example.com"

        mock_user_db = MagicMock()
        mock_user_db.update = AsyncMock()

        manager = UserManager(mock_user_db)

        with patch('app.auth.user_manager.datetime') as mock_datetime:
            mock_now = datetime(2024, 1, 15, 12, 0, 0)
            mock_datetime.utcnow.return_value = mock_now

            await manager.on_after_login(mock_user)

            mock_user_db.update.assert_called_once_with(
                mock_user,
                {"last_login": mock_now}
            )

    @pytest.mark.asyncio
    async def test_on_after_login_logs_event(self):
        """Test on_after_login logs successful login."""
        mock_user = MagicMock(spec=User)
        mock_user.user_id = 1
        mock_user.email = "test@example.com"

        mock_user_db = MagicMock()
        mock_user_db.update = AsyncMock()

        manager = UserManager(mock_user_db)

        with patch('app.auth.user_manager.logger') as mock_logger:
            await manager.on_after_login(mock_user)

            mock_logger.info.assert_called_once()
            call_args = mock_logger.info.call_args
            assert call_args[0][0] == "user_login_success"
            assert call_args[1]["user_id"] == mock_user.user_id
            assert call_args[1]["email"] == mock_user.email


class TestOnAfterForgotPassword:
    """Test on_after_forgot_password() lifecycle hook."""

    @pytest.mark.asyncio
    async def test_on_after_forgot_password_logs_event(self):
        """Test on_after_forgot_password logs password reset request."""
        mock_user = MagicMock(spec=User)
        mock_user.user_id = 1
        mock_user.email = "test@example.com"

        mock_user_db = MagicMock()
        manager = UserManager(mock_user_db)

        with patch('app.auth.user_manager.logger') as mock_logger:
            await manager.on_after_forgot_password(mock_user, "reset_token_123")

            mock_logger.info.assert_called_once()
            call_args = mock_logger.info.call_args
            assert call_args[0][0] == "password_reset_requested"
            assert call_args[1]["user_id"] == mock_user.user_id
            assert call_args[1]["email"] == mock_user.email


class TestOnAfterRequestVerify:
    """Test on_after_request_verify() lifecycle hook."""

    @pytest.mark.asyncio
    async def test_on_after_request_verify_logs_event(self):
        """Test on_after_request_verify logs verification request."""
        mock_user = MagicMock(spec=User)
        mock_user.user_id = 1
        mock_user.email = "test@example.com"

        mock_user_db = MagicMock()
        manager = UserManager(mock_user_db)

        with patch('app.auth.user_manager.logger') as mock_logger:
            await manager.on_after_request_verify(mock_user, "verify_token_123")

            mock_logger.info.assert_called_once()
            call_args = mock_logger.info.call_args
            assert call_args[0][0] == "email_verification_requested"
            assert call_args[1]["user_id"] == mock_user.user_id
            assert call_args[1]["email"] == mock_user.email


class TestOnAfterResetPassword:
    """Test on_after_reset_password() lifecycle hook."""

    @pytest.mark.asyncio
    async def test_on_after_reset_password_logs_event(self):
        """Test on_after_reset_password logs password reset completion."""
        mock_user = MagicMock(spec=User)
        mock_user.user_id = 1
        mock_user.email = "test@example.com"

        mock_user_db = MagicMock()
        manager = UserManager(mock_user_db)

        with patch('app.auth.user_manager.logger') as mock_logger:
            await manager.on_after_reset_password(mock_user)

            mock_logger.info.assert_called_once()
            call_args = mock_logger.info.call_args
            assert call_args[0][0] == "password_reset_completed"
            assert call_args[1]["user_id"] == mock_user.user_id
            assert call_args[1]["email"] == mock_user.email


class TestForgotPassword:
    """Test forgot_password() method."""

    @pytest.mark.asyncio
    async def test_forgot_password_generates_token(self):
        """Test forgot_password generates JWT reset token."""
        mock_user = MagicMock(spec=User)
        mock_user.id = 1
        mock_user.user_id = 1
        mock_user.email = "test@example.com"
        mock_user.hashed_password = "$2b$12$hashedpassword"

        mock_user_db = MagicMock()
        manager = UserManager(mock_user_db)

        # Patch at the module where it's imported (inside the function)
        with patch('fastapi_users.jwt.generate_jwt') as mock_generate_jwt:
            mock_generate_jwt.return_value = "test_reset_token"

            token = await manager.forgot_password(mock_user)

            assert token == "test_reset_token"
            mock_generate_jwt.assert_called_once()

    @pytest.mark.asyncio
    async def test_forgot_password_calls_after_hook(self):
        """Test forgot_password calls on_after_forgot_password hook."""
        mock_user = MagicMock(spec=User)
        mock_user.id = 1
        mock_user.user_id = 1
        mock_user.email = "test@example.com"
        mock_user.hashed_password = "$2b$12$hashedpassword"

        mock_user_db = MagicMock()
        manager = UserManager(mock_user_db)

        with patch('fastapi_users.jwt.generate_jwt') as mock_generate_jwt:
            mock_generate_jwt.return_value = "test_reset_token"

            with patch.object(manager, 'on_after_forgot_password', new_callable=AsyncMock) as mock_hook:
                await manager.forgot_password(mock_user)

                mock_hook.assert_called_once_with(mock_user, "test_reset_token", None)

    @pytest.mark.asyncio
    async def test_forgot_password_token_data_structure(self):
        """Test forgot_password generates token with correct data structure."""
        mock_user = MagicMock(spec=User)
        mock_user.id = 1
        mock_user.user_id = 1
        mock_user.email = "test@example.com"
        mock_user.hashed_password = "$2b$12$hashedpassword"

        mock_user_db = MagicMock()
        manager = UserManager(mock_user_db)

        with patch('fastapi_users.jwt.generate_jwt') as mock_generate_jwt:
            mock_generate_jwt.return_value = "test_token"

            await manager.forgot_password(mock_user)

            call_args = mock_generate_jwt.call_args
            token_data = call_args[0][0]

            assert "sub" in token_data
            assert token_data["sub"] == str(mock_user.id)
            assert "password_fgpt" in token_data
            assert "aud" in token_data


class TestAuthenticate:
    """Test authenticate() method."""

    @pytest.mark.asyncio
    async def test_authenticate_success_with_credentials_object(self):
        """Test authenticate succeeds with OAuth2PasswordRequestForm-like object."""
        mock_user = MagicMock(spec=User)
        mock_user.id = 1
        mock_user.hashed_password = "$2b$12$hashedpassword"
        mock_user.is_active = True

        mock_credentials = MagicMock()
        mock_credentials.username = "test@example.com"
        mock_credentials.password = "correct_password"

        mock_user_db = MagicMock()
        mock_user_db.update = AsyncMock()
        manager = UserManager(mock_user_db)
        manager.get_by_email = AsyncMock(return_value=mock_user)
        manager.password_helper.verify_and_update = MagicMock(return_value=(True, None))

        result = await manager.authenticate(mock_credentials)

        assert result is mock_user
        manager.get_by_email.assert_called_once_with("test@example.com")

    @pytest.mark.asyncio
    async def test_authenticate_success_with_dict_credentials(self):
        """Test authenticate succeeds with dictionary credentials."""
        mock_user = MagicMock(spec=User)
        mock_user.id = 1
        mock_user.hashed_password = "$2b$12$hashedpassword"
        mock_user.is_active = True

        credentials = {"username": "test@example.com", "password": "correct_password"}

        mock_user_db = MagicMock()
        mock_user_db.update = AsyncMock()
        manager = UserManager(mock_user_db)
        manager.get_by_email = AsyncMock(return_value=mock_user)
        manager.password_helper.verify_and_update = MagicMock(return_value=(True, None))

        result = await manager.authenticate(credentials)

        assert result is mock_user

    @pytest.mark.asyncio
    async def test_authenticate_returns_none_for_empty_username(self):
        """Test authenticate returns None when username is empty."""
        credentials = {"username": "", "password": "password"}

        mock_user_db = MagicMock()
        manager = UserManager(mock_user_db)

        result = await manager.authenticate(credentials)

        assert result is None

    @pytest.mark.asyncio
    async def test_authenticate_returns_none_for_empty_password(self):
        """Test authenticate returns None when password is empty."""
        credentials = {"username": "test@example.com", "password": ""}

        mock_user_db = MagicMock()
        manager = UserManager(mock_user_db)

        result = await manager.authenticate(credentials)

        assert result is None

    @pytest.mark.asyncio
    async def test_authenticate_returns_none_for_nonexistent_user(self):
        """Test authenticate returns None when user doesn't exist."""
        credentials = {"username": "nonexistent@example.com", "password": "password"}

        mock_user_db = MagicMock()
        manager = UserManager(mock_user_db)
        manager.get_by_email = AsyncMock(return_value=None)

        result = await manager.authenticate(credentials)

        assert result is None

    @pytest.mark.asyncio
    async def test_authenticate_returns_none_for_wrong_password(self):
        """Test authenticate returns None when password is incorrect."""
        mock_user = MagicMock(spec=User)
        mock_user.hashed_password = "$2b$12$hashedpassword"
        mock_user.is_active = True

        credentials = {"username": "test@example.com", "password": "wrong_password"}

        mock_user_db = MagicMock()
        manager = UserManager(mock_user_db)
        manager.get_by_email = AsyncMock(return_value=mock_user)
        manager.password_helper.verify_and_update = MagicMock(return_value=(False, None))

        result = await manager.authenticate(credentials)

        assert result is None

    @pytest.mark.asyncio
    async def test_authenticate_returns_none_for_inactive_user(self):
        """Test authenticate returns None when user is inactive."""
        mock_user = MagicMock(spec=User)
        mock_user.hashed_password = "$2b$12$hashedpassword"
        mock_user.is_active = False

        credentials = {"username": "test@example.com", "password": "correct_password"}

        mock_user_db = MagicMock()
        mock_user_db.update = AsyncMock()
        manager = UserManager(mock_user_db)
        manager.get_by_email = AsyncMock(return_value=mock_user)
        manager.password_helper.verify_and_update = MagicMock(return_value=(True, None))

        result = await manager.authenticate(credentials)

        assert result is None

    @pytest.mark.asyncio
    async def test_authenticate_updates_password_hash_if_needed(self):
        """Test authenticate updates password hash when algorithm changes."""
        mock_user = MagicMock(spec=User)
        mock_user.hashed_password = "$2b$12$oldhash"
        mock_user.is_active = True

        new_hash = "$2b$12$newhash"

        credentials = {"username": "test@example.com", "password": "correct_password"}

        mock_user_db = MagicMock()
        mock_user_db.update = AsyncMock()
        manager = UserManager(mock_user_db)
        manager.get_by_email = AsyncMock(return_value=mock_user)
        manager.password_helper.verify_and_update = MagicMock(return_value=(True, new_hash))

        result = await manager.authenticate(credentials)

        assert result is mock_user
        mock_user_db.update.assert_called_once_with(
            mock_user,
            {"hashed_password": new_hash}
        )

    @pytest.mark.asyncio
    async def test_authenticate_returns_none_on_exception(self):
        """Test authenticate returns None and logs error on exception."""
        credentials = {"username": "test@example.com", "password": "password"}

        mock_user_db = MagicMock()
        manager = UserManager(mock_user_db)
        manager.get_by_email = AsyncMock(side_effect=Exception("DB error"))

        with patch('app.auth.user_manager.logger') as mock_logger:
            result = await manager.authenticate(credentials)

            assert result is None
            mock_logger.error.assert_called_once()
            call_args = mock_logger.error.call_args
            assert call_args[0][0] == "authentication_failed"

    @pytest.mark.asyncio
    async def test_authenticate_with_missing_credentials_keys(self):
        """Test authenticate returns None when credentials dict is missing keys."""
        credentials = {}  # Missing both username and password

        mock_user_db = MagicMock()
        manager = UserManager(mock_user_db)

        result = await manager.authenticate(credentials)

        assert result is None


class TestUserManagerIntegration:
    """Integration tests for UserManager."""

    @pytest.mark.asyncio
    async def test_full_registration_flow(self):
        """Test complete user registration flow."""
        mock_user = MagicMock(spec=User)
        mock_user.id = 1
        mock_user.user_id = 1
        mock_user.email = "newuser@example.com"

        mock_session = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute = AsyncMock(return_value=mock_result)
        mock_session.add = MagicMock()
        mock_session.commit = AsyncMock()
        mock_session.refresh = AsyncMock()

        mock_user_db = MagicMock()
        mock_user_db.session = mock_session

        manager = UserManager(mock_user_db)

        with patch('app.auth.user_manager.logger'):
            await manager.on_after_register(mock_user)

            # Verify complete flow
            mock_session.execute.assert_called_once()
            mock_session.add.assert_called_once()
            mock_session.commit.assert_called_once()
            mock_session.refresh.assert_called_once()

    @pytest.mark.asyncio
    async def test_full_login_flow(self):
        """Test complete user login flow."""
        mock_user = MagicMock(spec=User)
        mock_user.user_id = 1
        mock_user.email = "user@example.com"
        mock_user.hashed_password = "$2b$12$hashedpassword"
        mock_user.is_active = True

        mock_user_db = MagicMock()
        mock_user_db.update = AsyncMock()

        manager = UserManager(mock_user_db)
        manager.get_by_email = AsyncMock(return_value=mock_user)
        manager.password_helper.verify_and_update = MagicMock(return_value=(True, None))

        credentials = {"username": "user@example.com", "password": "password123"}

        with patch('app.auth.user_manager.logger'):
            # Authenticate
            result = await manager.authenticate(credentials)
            assert result is mock_user

            # Login hook
            await manager.on_after_login(mock_user)
            mock_user_db.update.assert_called()
