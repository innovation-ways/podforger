"""
Unit tests for TTS API Server (DD-F007 Phase 1)

Tests verify that API server does NOT load VibeVoice model (worker does that).
This prevents dual model loading bug (14GB VRAM → 7GB VRAM).
"""

import pytest
import sys
from unittest.mock import AsyncMock, patch, MagicMock
from httpx import AsyncClient

# Mock heavy dependencies before importing
sys.modules['librosa'] = MagicMock()
sys.modules['torch'] = MagicMock()
sys.modules['transformers'] = MagicMock()
sys.modules['accelerate'] = MagicMock()
sys.modules['diffusers'] = MagicMock()
sys.modules['peft'] = MagicMock()
sys.modules['soundfile'] = MagicMock()
sys.modules['numba'] = MagicMock()
sys.modules['asyncpg'] = MagicMock()
sys.modules['numpy'] = MagicMock()
sys.modules['numpy.random'] = MagicMock()
sys.modules['sqlalchemy'] = MagicMock()
sys.modules['sqlalchemy.ext'] = MagicMock()
sys.modules['sqlalchemy.ext.asyncio'] = MagicMock()

from tts_service.api_server import app


class TestApiServerModelLoading:
    """Tests for API server model loading behavior"""

    @pytest.mark.asyncio
    async def test_api_server_does_not_load_model(self):
        """
        API server should NOT load TTS model (worker does that).

        This test verifies the fix for dual model loading bug (DD-F007 Phase 1).
        Before fix: API server + worker both load 7GB model = 14GB total
        After fix: Only worker loads model = 7GB total
        """
        # Mock VibeVoiceClient to track initialization
        with patch('tts_service.api_server.VibeVoiceClient') as mock_client_class:
            mock_client_instance = AsyncMock()
            mock_client_class.return_value = mock_client_instance

            # Mock initialize_tts_jobs_api to avoid database dependency
            with patch('tts_service.api_server.initialize_tts_jobs_api', new_callable=AsyncMock):
                # Trigger startup event
                async with AsyncClient(app=app, base_url="http://test") as client:
                    response = await client.get("/health")

                # Assert: VibeVoiceClient was NOT instantiated
                mock_client_class.assert_not_called()

                # Assert: initialize() was NOT called
                mock_client_instance.initialize.assert_not_called()

    @pytest.mark.asyncio
    async def test_deprecated_generate_endpoint_returns_410(self):
        """Deprecated /generate endpoint should return HTTP 410 Gone"""
        # Mock initialize_tts_jobs_api
        with patch('tts_service.api_server.initialize_tts_jobs_api', new_callable=AsyncMock):
            async with AsyncClient(app=app, base_url="http://test") as client:
                response = await client.post(
                    "/generate",
                    json={
                        "text": "Hello world",
                        "voice_file": "alex"
                    }
                )

                # Assert: HTTP 410 Gone
                assert response.status_code == 410
                assert "deprecated" in response.json()["detail"].lower()

    @pytest.mark.asyncio
    async def test_deprecated_multi_speaker_endpoint_returns_410(self):
        """Deprecated /generate_multi_speaker endpoint should return HTTP 410 Gone"""
        # Mock initialize_tts_jobs_api
        with patch('tts_service.api_server.initialize_tts_jobs_api', new_callable=AsyncMock):
            async with AsyncClient(app=app, base_url="http://test") as client:
                response = await client.post(
                    "/generate_multi_speaker",
                    json={
                        "text": "Speaker 0: Hello! Speaker 1: Hi there!",
                        "voice_files": ["alex", "sarah"]
                    }
                )

                # Assert: HTTP 410 Gone
                assert response.status_code == 410
                assert "deprecated" in response.json()["detail"].lower()

    @pytest.mark.asyncio
    async def test_health_endpoint_works_without_tts_client(self):
        """Health endpoint should work even without TTS client loaded"""
        # Mock initialize_tts_jobs_api
        with patch('tts_service.api_server.initialize_tts_jobs_api', new_callable=AsyncMock):
            async with AsyncClient(app=app, base_url="http://test") as client:
                response = await client.get("/health")

                # Health check should indicate service is operational
                # (even without TTS client, since worker handles generation)
                assert response.status_code in [200, 503]  # Either healthy or not ready

    @pytest.mark.asyncio
    async def test_tts_jobs_router_still_included(self):
        """TTS jobs router (DD-16 async pattern) should still be available"""
        # Mock initialize_tts_jobs_api and database
        with patch('tts_service.api_server.initialize_tts_jobs_api', new_callable=AsyncMock):
            async with AsyncClient(app=app, base_url="http://test") as client:
                # Check that /api/v1/tts routes exist
                response = await client.get("/api/v1/tts/jobs")

                # Should return 401 (unauthorized) or 200/422, not 404
                # This verifies router is included
                assert response.status_code != 404
