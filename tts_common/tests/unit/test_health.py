"""
Unit tests for health endpoints.

Tests health router creation and endpoint behavior.
"""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from tts_common.api.health import create_health_router


class TestCreateHealthRouter:
    """Tests for create_health_router factory."""

    def test_create_health_router_returns_router(self) -> None:
        """Test create_health_router returns APIRouter."""
        router = create_health_router(
            service_name="test-service",
            check_ready=lambda: True,
            get_status=lambda: {"model_loaded": True},
        )
        assert router is not None

    def test_create_health_router_has_health_route(self) -> None:
        """Test router has /health endpoint."""
        router = create_health_router(
            service_name="test-service",
            check_ready=lambda: True,
            get_status=lambda: {},
        )
        routes = [r.path for r in router.routes]
        assert "/health" in routes or any("/health" in r for r in routes)

    def test_create_health_router_has_ready_route(self) -> None:
        """Test router has /ready endpoint."""
        router = create_health_router(
            service_name="test-service",
            check_ready=lambda: True,
            get_status=lambda: {},
        )
        routes = [r.path for r in router.routes]
        assert "/ready" in routes or any("/ready" in r for r in routes)


class TestHealthEndpoint:
    """Tests for /health endpoint."""

    @pytest.fixture
    def app_healthy(self) -> FastAPI:
        """Create FastAPI app with healthy service."""
        app = FastAPI()
        router = create_health_router(
            service_name="test-service",
            check_ready=lambda: True,
            get_status=lambda: {"model_loaded": True, "voices_cached": 5},
        )
        app.include_router(router)
        return app

    def test_health_endpoint_returns_200(self, app_healthy: FastAPI) -> None:
        """Test health endpoint returns 200."""
        client = TestClient(app_healthy)
        response = client.get("/health")
        assert response.status_code == 200

    def test_health_endpoint_returns_service_name(self, app_healthy: FastAPI) -> None:
        """Test health endpoint includes service name."""
        client = TestClient(app_healthy)
        response = client.get("/health")
        data = response.json()
        assert "service" in data
        assert data["service"] == "test-service"

    def test_health_endpoint_returns_status_info(self, app_healthy: FastAPI) -> None:
        """Test health endpoint includes status info from get_status."""
        client = TestClient(app_healthy)
        response = client.get("/health")
        data = response.json()
        assert "model_loaded" in data
        assert data["model_loaded"] is True


class TestReadyEndpoint:
    """Tests for /ready endpoint."""

    @pytest.fixture
    def app_ready(self) -> FastAPI:
        """Create FastAPI app with ready service."""
        app = FastAPI()
        router = create_health_router(
            service_name="test-service",
            check_ready=lambda: True,
            get_status=lambda: {},
        )
        app.include_router(router)
        return app

    @pytest.fixture
    def app_not_ready(self) -> FastAPI:
        """Create FastAPI app with not-ready service."""
        app = FastAPI()
        router = create_health_router(
            service_name="test-service",
            check_ready=lambda: False,
            get_status=lambda: {},
        )
        app.include_router(router)
        return app

    def test_ready_endpoint_returns_200_when_ready(self, app_ready: FastAPI) -> None:
        """Test ready endpoint returns 200 when service is ready."""
        client = TestClient(app_ready)
        response = client.get("/ready")
        assert response.status_code == 200

    def test_ready_endpoint_returns_status_ready(self, app_ready: FastAPI) -> None:
        """Test ready endpoint returns status ready."""
        client = TestClient(app_ready)
        response = client.get("/ready")
        data = response.json()
        assert data.get("status") == "ready" or data.get("ready") is True

    def test_ready_endpoint_returns_503_when_not_ready(self, app_not_ready: FastAPI) -> None:
        """Test ready endpoint returns 503 when service is not ready."""
        client = TestClient(app_not_ready)
        response = client.get("/ready")
        assert response.status_code == 503


class TestHealthRouterPrefix:
    """Tests for router prefix configuration."""

    def test_router_with_api_prefix(self) -> None:
        """Test router can be mounted with /api prefix."""
        app = FastAPI()
        router = create_health_router(
            service_name="test-service",
            check_ready=lambda: True,
            get_status=lambda: {},
        )
        app.include_router(router, prefix="/api")

        client = TestClient(app)
        # Should be accessible at /api/health
        response = client.get("/api/health")
        assert response.status_code == 200
