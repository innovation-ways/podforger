"""
Unit tests for main.py application entry point.

TDD: Write tests FIRST, then implement to make them pass.
"""

from unittest.mock import MagicMock, patch

import pytest


class TestMainApplication:
    """Tests for main FastAPI application."""

    def test_create_app_returns_fastapi_instance(self):
        """Test create_app returns a FastAPI app."""
        from fastapi import FastAPI

        # Mock the settings to avoid validation
        with patch(
            "vibevoice_service.main.get_settings"
        ) as mock_settings:
            mock_settings.return_value = MagicMock()

            from vibevoice_service.main import create_app

            app = create_app()
            assert isinstance(app, FastAPI)

    def test_app_title(self):
        """Test app has correct title."""
        with patch(
            "vibevoice_service.main.get_settings"
        ) as mock_settings:
            mock_settings.return_value = MagicMock()

            from vibevoice_service.main import create_app

            app = create_app()
            assert app.title == "VibeVoice TTS Service"

    def test_health_router_included(self):
        """Test health router is included in app."""
        with patch(
            "vibevoice_service.main.get_settings"
        ) as mock_settings:
            mock_settings.return_value = MagicMock()

            from vibevoice_service.main import create_app

            app = create_app()

            # Check that health routes are registered
            routes = [route.path for route in app.routes]
            assert "/api/health" in routes
            assert "/api/ready" in routes
            assert "/api/voices" in routes


class TestApplicationConfiguration:
    """Tests for application configuration."""

    def test_app_has_lifespan(self):
        """Test app is configured with lifespan."""
        with patch(
            "vibevoice_service.main.get_settings"
        ) as mock_settings:
            mock_settings.return_value = MagicMock()

            from vibevoice_service.main import create_app

            app = create_app()
            assert app.router.lifespan_context is not None

    def test_app_description(self):
        """Test app has description."""
        with patch(
            "vibevoice_service.main.get_settings"
        ) as mock_settings:
            mock_settings.return_value = MagicMock()

            from vibevoice_service.main import create_app

            app = create_app()
            assert "TTS service" in app.description

    def test_app_version(self):
        """Test app has version."""
        with patch(
            "vibevoice_service.main.get_settings"
        ) as mock_settings:
            mock_settings.return_value = MagicMock()

            from vibevoice_service.main import create_app

            app = create_app()
            assert app.version == "1.0.0"
