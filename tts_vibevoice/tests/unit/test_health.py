"""
Unit tests for health API endpoints.

TDD: Write tests FIRST, then implement to make them pass.
"""

from datetime import datetime
from unittest.mock import MagicMock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from vibevoice_service.api.health import create_health_router, set_worker


class TestHealthEndpoints:
    """Tests for health API endpoints."""

    @pytest.fixture
    def mock_worker(self):
        """Create mock worker for tests."""
        worker = MagicMock()
        worker.is_ready = True
        worker.worker_id = "test-worker-123"
        worker.client = MagicMock()
        worker.client.is_ready = True
        worker.client.cached_voices = ["voice0", "voice1"]
        worker.get_status.return_value = {
            "worker_id": "test-worker-123",
            "provider": "vibevoice",
            "model_loaded": True,
            "voices_cached": 2,
            "gpu_available": False,
            "gpu_memory_used_mb": 0.0,
            "inference_steps": 8,
            "device": "cpu",
        }
        return worker

    @pytest.fixture
    def test_app(self, mock_worker):
        """Create test app with mocked worker."""
        set_worker(mock_worker)
        app = FastAPI()
        app.include_router(create_health_router())
        return app

    @pytest.fixture
    def test_client(self, test_app):
        """Create test client."""
        return TestClient(test_app)

    def test_health_endpoint_returns_ok(self, test_client):
        """Test /api/health returns 200 OK."""
        response = test_client.get("/api/health")
        assert response.status_code == 200

    def test_health_endpoint_structure(self, test_client):
        """Test /api/health returns expected structure."""
        response = test_client.get("/api/health")
        data = response.json()

        assert "status" in data
        assert "service" in data
        assert data["service"] == "vibevoice-tts"

    def test_health_endpoint_includes_worker_status(self, test_client):
        """Test /api/health includes worker status when ready."""
        response = test_client.get("/api/health")
        data = response.json()

        assert "provider" in data
        assert data["provider"] == "vibevoice"
        assert "model_loaded" in data

    def test_ready_endpoint_when_ready(self, test_client):
        """Test /api/ready returns 200 when ready."""
        response = test_client.get("/api/ready")
        assert response.status_code == 200

    def test_ready_endpoint_when_not_ready(self, mock_worker):
        """Test /api/ready returns 503 when not ready."""
        mock_worker.is_ready = False

        set_worker(mock_worker)
        app = FastAPI()
        app.include_router(create_health_router())
        client = TestClient(app)

        response = client.get("/api/ready")
        assert response.status_code == 503

    def test_ready_endpoint_message(self, test_client):
        """Test /api/ready returns appropriate message."""
        response = test_client.get("/api/ready")
        data = response.json()

        assert "status" in data
        assert data["status"] == "ready"

    def test_voices_endpoint_returns_list(self, test_client):
        """Test /api/voices returns list of voices."""
        response = test_client.get("/api/voices")
        assert response.status_code == 200

        data = response.json()
        assert "voices" in data
        assert isinstance(data["voices"], list)
        assert "voice0" in data["voices"]
        assert "voice1" in data["voices"]

    def test_voices_endpoint_count(self, test_client):
        """Test /api/voices returns voice count."""
        response = test_client.get("/api/voices")
        data = response.json()

        assert "count" in data
        assert data["count"] == 2

    def test_health_status_healthy_when_ready(self, test_client):
        """Test health status is 'healthy' when model ready."""
        response = test_client.get("/api/health")
        data = response.json()

        assert data["status"] == "healthy"

    def test_health_when_no_worker(self):
        """Test health endpoint handles no worker gracefully."""
        # Reset worker to None
        set_worker(None)

        app = FastAPI()
        app.include_router(create_health_router())
        client = TestClient(app)

        response = client.get("/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "starting"

    def test_ready_when_no_worker(self):
        """Test ready endpoint returns 503 when no worker."""
        set_worker(None)

        app = FastAPI()
        app.include_router(create_health_router())
        client = TestClient(app)

        response = client.get("/api/ready")
        assert response.status_code == 503

    def test_voices_when_no_worker(self):
        """Test voices endpoint returns 503 when no worker."""
        set_worker(None)

        app = FastAPI()
        app.include_router(create_health_router())
        client = TestClient(app)

        response = client.get("/api/voices")
        assert response.status_code == 503
