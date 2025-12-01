"""Unit tests for auth/backend.py - FastAPI-Users authentication backend.

Tests JWT strategy creation and authentication backend configuration.
Target: 100% coverage of backend.py
"""

import pytest
from unittest.mock import patch, MagicMock


class TestGetJwtStrategy:
    """Test get_jwt_strategy() function."""

    def test_get_jwt_strategy_returns_jwt_strategy(self):
        """Test get_jwt_strategy returns JWTStrategy instance."""
        from app.auth.backend import get_jwt_strategy
        from fastapi_users.authentication import JWTStrategy

        strategy = get_jwt_strategy()

        assert isinstance(strategy, JWTStrategy)

    def test_get_jwt_strategy_uses_settings_secret_key(self):
        """Test get_jwt_strategy uses secret key from settings."""
        from app.auth.backend import get_jwt_strategy
        from app.core.config import settings

        strategy = get_jwt_strategy()

        # Verify it uses the actual secret key from settings
        assert strategy.secret == settings.SECRET_KEY
        assert strategy.secret is not None
        assert len(strategy.secret) > 0

    def test_get_jwt_strategy_sets_lifetime(self):
        """Test get_jwt_strategy sets 1-hour lifetime."""
        from app.auth.backend import get_jwt_strategy

        strategy = get_jwt_strategy()

        assert strategy.lifetime_seconds == 3600

    def test_get_jwt_strategy_uses_settings_algorithm(self):
        """Test get_jwt_strategy uses algorithm from settings."""
        from app.auth.backend import get_jwt_strategy
        from app.core.config import settings

        strategy = get_jwt_strategy()

        # Verify it uses the actual algorithm from settings
        assert strategy.algorithm == settings.JWT_ALGORITHM


class TestBearerTransport:
    """Test bearer_transport configuration."""

    def test_bearer_transport_exists(self):
        """Test bearer_transport is configured."""
        from app.auth.backend import bearer_transport
        from fastapi_users.authentication import BearerTransport

        assert isinstance(bearer_transport, BearerTransport)

    def test_bearer_transport_has_scheme(self):
        """Test bearer_transport has OAuth2 scheme configured."""
        from app.auth.backend import bearer_transport

        # Verify scheme exists and is properly configured
        assert bearer_transport.scheme is not None
        # The scheme model contains the tokenUrl in scopes or model_fields
        assert hasattr(bearer_transport, 'scheme')


class TestAuthBackend:
    """Test auth_backend configuration."""

    def test_auth_backend_exists(self):
        """Test auth_backend is configured."""
        from app.auth.backend import auth_backend
        from fastapi_users.authentication import AuthenticationBackend

        assert isinstance(auth_backend, AuthenticationBackend)

    def test_auth_backend_has_correct_name(self):
        """Test auth_backend has name 'jwt'."""
        from app.auth.backend import auth_backend

        assert auth_backend.name == "jwt"

    def test_auth_backend_uses_bearer_transport(self):
        """Test auth_backend uses bearer_transport."""
        from app.auth.backend import auth_backend, bearer_transport

        assert auth_backend.transport == bearer_transport

    def test_auth_backend_uses_get_jwt_strategy(self):
        """Test auth_backend uses get_jwt_strategy function."""
        from app.auth.backend import auth_backend, get_jwt_strategy

        assert auth_backend.get_strategy == get_jwt_strategy


class TestBackendIntegration:
    """Integration tests for auth backend."""

    def test_backend_can_create_strategy(self):
        """Test auth_backend can create a strategy instance."""
        from app.auth.backend import auth_backend

        strategy = auth_backend.get_strategy()

        assert strategy is not None
        assert hasattr(strategy, 'secret')
        assert hasattr(strategy, 'lifetime_seconds')
        assert hasattr(strategy, 'algorithm')

    def test_multiple_strategy_calls_return_new_instances(self):
        """Test get_strategy returns new instance each time."""
        from app.auth.backend import get_jwt_strategy

        strategy1 = get_jwt_strategy()
        strategy2 = get_jwt_strategy()

        # They should be separate instances
        assert strategy1 is not strategy2

    def test_strategy_configuration_is_consistent(self):
        """Test strategy configuration is consistent across calls."""
        from app.auth.backend import get_jwt_strategy

        strategy1 = get_jwt_strategy()
        strategy2 = get_jwt_strategy()

        assert strategy1.lifetime_seconds == strategy2.lifetime_seconds
        assert strategy1.algorithm == strategy2.algorithm
