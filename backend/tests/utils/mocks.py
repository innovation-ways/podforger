"""
Mock factories for unit tests.

Provides pre-configured mocks for common dependencies.
"""

from unittest.mock import AsyncMock, MagicMock
from datetime import datetime


class MockDatabaseSession:
    """Mock database session with common methods."""

    def __init__(self):
        self.add = MagicMock()
        self.commit = AsyncMock()
        self.rollback = AsyncMock()
        self.refresh = AsyncMock()
        self.execute = AsyncMock()
        self.close = AsyncMock()
        self.flush = AsyncMock()

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        pass


class MockLLMClient:
    """Mock LLM client (Ollama/OpenAI/Anthropic)."""

    def __init__(self, provider="ollama"):
        self.provider = provider
        self.generate = AsyncMock(
            return_value={
                "response": f"Test response from {provider}",
                "prompt_eval_count": 100,
                "eval_count": 50,
            }
        )


class MockTTSClient:
    """Mock TTS client (VibeVoice)."""

    def __init__(self):
        self.generate_audio = AsyncMock(return_value=b"WAV audio data")
        self.check_health = AsyncMock(return_value=True)


class MockS3Client:
    """Mock S3/storage client."""

    def __init__(self):
        self.upload_fileobj = MagicMock()
        self.download_fileobj = MagicMock()
        self.generate_presigned_url = MagicMock(return_value="https://example.com/file.mp3")


def create_mock_http_response(status_code=200, json_data=None, content=None):
    """Create mock HTTP response."""
    response = AsyncMock()
    response.status_code = status_code
    response.json = AsyncMock(return_value=json_data or {})
    response.content = content or b""
    response.text = content.decode() if content else ""
    return response
