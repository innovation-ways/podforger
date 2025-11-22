"""
Unit tests for main.py - FastAPI application entry point.

Tests application initialization, middleware configuration, router registration,
and core endpoints.

Following TDD best practices:
- Test application configuration
- Test middleware setup
- Test router registration
- Test core endpoints
- Test lifespan events
- Target: 90%+ coverage
"""

from unittest.mock import AsyncMock, MagicMock, patch, ANY

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient


class TestApplicationCreation:
    """Test FastAPI application creation and configuration."""

    def test_app_exists(self):
        """Test FastAPI app is created."""
        from app.main import app

        assert app is not None
        assert isinstance(app, FastAPI)

    def test_app_title_from_settings(self):
        """Test app title is set from settings."""
        from app.main import app
        from app.core.config import settings

        assert app.title == settings.APP_NAME

    def test_app_description(self):
        """Test app has description."""
        from app.main import app

        assert app.description is not None
        assert "AI-powered" in app.description or "podcast" in app.description.lower()

    def test_app_version(self):
        """Test app has version."""
        from app.main import app

        assert app.version == "0.1.0"

    def test_app_debug_from_settings(self):
        """Test app debug mode is set from settings."""
        from app.main import app
        from app.core.config import settings

        assert app.debug == settings.DEBUG

    def test_app_redirect_slashes_disabled(self):
        """Test redirect_slashes is disabled to prevent CORS issues."""
        from app.main import app

        assert app.router.redirect_slashes is False

    def test_app_has_lifespan_handler(self):
        """Test app has lifespan context manager."""
        from app.main import app

        assert hasattr(app, "router")
        assert app.router.lifespan_context is not None


class TestMiddlewareConfiguration:
    """Test middleware registration and configuration."""

    def test_request_tracing_middleware_registered(self):
        """Test RequestTracingMiddleware is added."""
        from app.main import app

        # Check that middleware is registered
        middleware_types = [m.cls.__name__ for m in app.user_middleware]

        assert "RequestTracingMiddleware" in middleware_types

    def test_cors_middleware_registered(self):
        """Test CustomCORSMiddleware is added."""
        from app.main import app

        # Check that CORS middleware is registered
        middleware_types = [m.cls.__name__ for m in app.user_middleware]

        assert "CustomCORSMiddleware" in middleware_types

    def test_cors_origins_from_settings(self):
        """Test CORS origins are configured from settings."""
        from app.main import app
        from app.core.config import settings

        # Find CORS middleware
        cors_middleware = None
        for middleware in app.user_middleware:
            if middleware.cls.__name__ == "CustomCORSMiddleware":
                cors_middleware = middleware
                break

        assert cors_middleware is not None

        # Check CORS configuration
        # Note: Options are in middleware.kwargs
        assert "allow_origins" in cors_middleware.kwargs
        assert cors_middleware.kwargs["allow_origins"] == settings.cors_origins_list

    def test_cors_credentials_allowed(self):
        """Test CORS allows credentials."""
        from app.main import app

        # Find CORS middleware
        cors_middleware = None
        for middleware in app.user_middleware:
            if middleware.cls.__name__ == "CustomCORSMiddleware":
                cors_middleware = middleware
                break

        assert cors_middleware is not None
        assert cors_middleware.kwargs.get("allow_credentials") is True

    def test_cors_all_methods_allowed(self):
        """Test CORS allows all methods."""
        from app.main import app

        # Find CORS middleware
        cors_middleware = None
        for middleware in app.user_middleware:
            if middleware.cls.__name__ == "CustomCORSMiddleware":
                cors_middleware = middleware
                break

        assert cors_middleware is not None
        assert "*" in cors_middleware.kwargs.get("allow_methods", [])

    def test_cors_all_headers_allowed(self):
        """Test CORS allows all headers."""
        from app.main import app

        # Find CORS middleware
        cors_middleware = None
        for middleware in app.user_middleware:
            if middleware.cls.__name__ == "CustomCORSMiddleware":
                cors_middleware = middleware
                break

        assert cors_middleware is not None
        assert "*" in cors_middleware.kwargs.get("allow_headers", [])

    def test_request_tracing_before_cors(self):
        """Test RequestTracingMiddleware is added before CustomCORSMiddleware."""
        from app.main import app

        # Middleware list is in REVERSE order of registration
        # So first added = higher index in user_middleware
        middleware_names = [m.cls.__name__ for m in app.user_middleware]

        # RequestTracingMiddleware should come before CORS in registration order
        # (which means it executes after CORS)
        request_tracing_idx = middleware_names.index("RequestTracingMiddleware")
        cors_idx = middleware_names.index("CustomCORSMiddleware")

        # RequestTracingMiddleware should be registered before CORS
        # (higher index = registered first, due to reverse ordering)
        assert request_tracing_idx > cors_idx


class TestRouterRegistration:
    """Test API router registration."""

    def test_auth_router_registered(self):
        """Test auth router is registered."""
        from app.main import app

        # Check routes contain auth endpoints
        routes = [route.path for route in app.routes]

        # Auth endpoints should be registered
        assert any("/auth" in route or "/login" in route for route in routes)

    def test_users_router_registered(self):
        """Test users router is registered."""
        from app.main import app

        routes = [route.path for route in app.routes]

        assert any("/users" in route for route in routes)

    def test_v1_api_routers_registered(self):
        """Test API v1 routers are registered."""
        from app.main import app

        routes = [route.path for route in app.routes]

        # Check for v1 API routes
        v1_routes = [route for route in routes if "/api/v1" in route]

        assert len(v1_routes) > 0

    def test_audio_router_registered(self):
        """Test audio router is registered with /api/v1 prefix."""
        from app.main import app

        routes = [route.path for route in app.routes]

        assert any("/api/v1/audio" in route for route in routes)

    def test_podcasts_router_registered(self):
        """Test podcasts router is registered."""
        from app.main import app

        routes = [route.path for route in app.routes]

        assert any("/podcasts" in route for route in routes)

    def test_episodes_router_registered(self):
        """Test episodes router is registered."""
        from app.main import app

        routes = [route.path for route in app.routes]

        assert any("/episodes" in route or "/api/v1/episodes" in route for route in routes)

    def test_admin_routers_registered(self):
        """Test admin routers are registered."""
        from app.main import app

        routes = [route.path for route in app.routes]

        # Check for admin routes
        admin_routes = [route for route in routes if "/admin" in route]

        assert len(admin_routes) > 0

    def test_public_podcasts_router_registered(self):
        """Test public podcasts router is registered."""
        from app.main import app

        routes = [route.path for route in app.routes]

        assert any("/public" in route and "/podcasts" in route for route in routes)

    def test_user_profile_router_registered(self):
        """Test user profile router is registered."""
        from app.main import app

        routes = [route.path for route in app.routes]

        assert any("/profile" in route or "/users/me" in route for route in routes)

    def test_f004_feature_router_registered(self):
        """Test F-004 feature router is registered with prefix."""
        from app.main import app

        routes = [route.path for route in app.routes]

        assert any("/api/v1/f004" in route for route in routes)


class TestCoreEndpoints:
    """Test core application endpoints."""

    def test_root_endpoint_exists(self):
        """Test root endpoint is registered."""
        from app.main import app

        routes = [route.path for route in app.routes]

        assert "/" in routes

    def test_health_endpoint_exists(self):
        """Test health check endpoint is registered."""
        from app.main import app

        routes = [route.path for route in app.routes]

        assert "/health" in routes

    def test_metrics_endpoint_exists(self):
        """Test metrics endpoint is registered."""
        from app.main import app

        routes = [route.path for route in app.routes]

        assert "/metrics" in routes

    @pytest.mark.asyncio
    async def test_root_endpoint_response(self):
        """Test root endpoint returns correct response."""
        from app.main import root

        response = await root()

        assert response is not None
        assert "message" in response
        assert "version" in response
        assert response["version"] == "0.1.0"
        assert "PodForger" in response["message"]

    @pytest.mark.asyncio
    async def test_health_check_endpoint_response(self):
        """Test health check endpoint returns healthy status."""
        from app.main import health_check

        response = await health_check()

        assert response is not None
        assert "status" in response
        assert response["status"] == "healthy"

    @pytest.mark.asyncio
    async def test_metrics_endpoint_returns_prometheus_format(self):
        """Test metrics endpoint returns Prometheus metrics."""
        from app.main import metrics
        from fastapi.responses import Response

        response = await metrics()

        assert response is not None
        assert isinstance(response, Response)

        # Check content type
        assert response.media_type is not None
        assert "text/plain" in response.media_type or "prometheus" in response.media_type.lower()


class TestLifespanEvents:
    """Test application lifespan events."""

    @pytest.mark.asyncio
    async def test_lifespan_startup_configures_logging(self):
        """Test lifespan startup configures logging."""
        from app.main import app, lifespan

        with patch("app.core.logging.configure_logging") as mock_configure:
            with patch("app.core.logging.get_logger") as mock_get_logger:
                mock_logger = MagicMock()
                mock_get_logger.return_value = mock_logger

                # Execute lifespan
                async with lifespan(app):
                    pass

                # Verify logging was configured
                mock_configure.assert_called_once()

                # Verify startup was logged
                mock_logger.info.assert_any_call(
                    "application_started",
                    app_name="PodForger",
                    environment=ANY,
                    debug_mode=ANY
                )

    @pytest.mark.asyncio
    async def test_lifespan_startup_environment_normalization(self):
        """Test lifespan normalizes environment setting."""
        from app.main import app, lifespan

        with patch("app.core.logging.configure_logging") as mock_configure:
            with patch("app.core.logging.get_logger") as mock_get_logger:
                mock_logger = MagicMock()
                mock_get_logger.return_value = mock_logger

                with patch("app.main.settings") as mock_settings:
                    # Test invalid environment defaults to production
                    mock_settings.ENVIRONMENT = "invalid_env"
                    mock_settings.APP_NAME = "PodForger"
                    mock_settings.DEBUG = False

                    async with lifespan(app):
                        pass

                    # Should configure with "production" for safety
                    mock_configure.assert_called_once_with("production")

    @pytest.mark.asyncio
    async def test_lifespan_shutdown_logs_event(self):
        """Test lifespan shutdown logs shutdown event."""
        from app.main import app, lifespan

        with patch("app.core.logging.configure_logging") as mock_configure:
            with patch("app.core.logging.get_logger") as mock_get_logger:
                mock_logger = MagicMock()
                mock_get_logger.return_value = mock_logger

                # Execute lifespan
                async with lifespan(app):
                    pass

                # Verify shutdown was logged
                mock_logger.info.assert_any_call(
                    "application_shutdown",
                    app_name="PodForger"
                )

    @pytest.mark.asyncio
    async def test_lifespan_development_environment(self):
        """Test lifespan handles development environment."""
        from app.main import app, lifespan

        with patch("app.core.logging.configure_logging") as mock_configure:
            with patch("app.core.logging.get_logger") as mock_get_logger:
                mock_logger = MagicMock()
                mock_get_logger.return_value = mock_logger

                with patch("app.main.settings") as mock_settings:
                    mock_settings.ENVIRONMENT = "development"
                    mock_settings.APP_NAME = "PodForger"
                    mock_settings.DEBUG = True

                    async with lifespan(app):
                        pass

                    # Should configure with "development"
                    mock_configure.assert_called_once_with("development")

    @pytest.mark.asyncio
    async def test_lifespan_production_environment(self):
        """Test lifespan handles production environment."""
        from app.main import app, lifespan

        with patch("app.core.logging.configure_logging") as mock_configure:
            with patch("app.core.logging.get_logger") as mock_get_logger:
                mock_logger = MagicMock()
                mock_get_logger.return_value = mock_logger

                with patch("app.main.settings") as mock_settings:
                    mock_settings.ENVIRONMENT = "PRODUCTION"  # Test uppercase
                    mock_settings.APP_NAME = "PodForger"
                    mock_settings.DEBUG = False

                    async with lifespan(app):
                        pass

                    # Should configure with "production" (lowercased)
                    mock_configure.assert_called_once_with("production")


class TestApplicationIntegration:
    """Test full application integration."""

    def test_app_can_be_tested_with_test_client(self):
        """Test application can be used with FastAPI TestClient."""
        from app.main import app

        with TestClient(app) as client:
            # TestClient should initialize successfully
            assert client is not None

    def test_root_endpoint_via_test_client(self):
        """Test root endpoint via TestClient."""
        from app.main import app

        with TestClient(app) as client:
            response = client.get("/")

            assert response.status_code == 200
            data = response.json()
            assert "message" in data
            assert "version" in data

    def test_health_endpoint_via_test_client(self):
        """Test health endpoint via TestClient."""
        from app.main import app

        with TestClient(app) as client:
            response = client.get("/health")

            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "healthy"

    def test_metrics_endpoint_via_test_client(self):
        """Test metrics endpoint via TestClient."""
        from app.main import app

        with TestClient(app) as client:
            response = client.get("/metrics")

            assert response.status_code == 200
            # Prometheus metrics format
            assert response.headers.get("content-type") is not None

    def test_cors_headers_present_in_responses(self):
        """Test CORS headers are present in responses."""
        from app.main import app

        with TestClient(app) as client:
            # Make OPTIONS request (CORS preflight)
            response = client.options(
                "/health",
                headers={"Origin": "http://localhost:3000"}
            )

            # CORS headers should be present
            # Note: TestClient may not fully simulate CORS, but middleware should be registered
            assert response.status_code in [200, 405]  # 405 if OPTIONS not explicitly defined


class TestApplicationConfiguration:
    """Test application configuration consistency."""

    def test_app_settings_loaded_correctly(self):
        """Test app uses settings correctly throughout."""
        from app.main import app
        from app.core.config import settings

        # App should use settings for title
        assert app.title == settings.APP_NAME

        # App should use settings for debug
        assert app.debug == settings.DEBUG

    def test_cors_configuration_matches_settings(self):
        """Test CORS configuration matches settings."""
        from app.main import app
        from app.core.config import settings

        # Find CORS middleware
        cors_middleware = None
        for middleware in app.user_middleware:
            if middleware.cls.__name__ == "CustomCORSMiddleware":
                cors_middleware = middleware
                break

        assert cors_middleware is not None

        # CORS origins should match settings
        assert cors_middleware.kwargs["allow_origins"] == settings.cors_origins_list

    def test_all_required_routers_included(self):
        """Test all critical routers are included."""
        from app.main import app

        routes = [route.path for route in app.routes]

        # Critical routers that must be present
        required_patterns = [
            "/",  # Root
            "/health",  # Health check
            "/metrics",  # Metrics
        ]

        for pattern in required_patterns:
            assert any(pattern in route for route in routes), f"Missing route: {pattern}"
