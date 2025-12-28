"""
Unit tests for LLM Client implementations.

Tests Ollama, OpenAI, and Anthropic client adapters with mocked responses.
"""

import json
from unittest.mock import AsyncMock, Mock, patch

import pytest
from httpx import Response

from app.services.llm_clients.ollama_client import OllamaClient
from app.services.llm_clients.openai_client import OpenAIClient
from app.services.llm_clients.anthropic_client import AnthropicClient


class TestOllamaClient:
    """Test suite for Ollama LLM client."""

    @pytest.mark.asyncio
    async def test_chat_completion_success(self) -> None:
        """Test successful Ollama chat completion."""
        # Arrange
        client = OllamaClient(model_name="llama3.2", api_endpoint="http://iw-dev-01:11434")

        mock_response_data = {
            "message": {"content": '{"is_relevant": true, "confidence_score": 92}'},
            "prompt_eval_count": 1500,
            "eval_count": 200,
        }

        mock_response = Mock(spec=Response)
        mock_response.json.return_value = mock_response_data
        mock_response.raise_for_status = Mock()

        with patch.object(client.client, "post", return_value=mock_response) as mock_post:
            # Act
            result = await client.chat_completion(
                messages=[{"role": "user", "content": "Test prompt"}],
                temperature=0.3,
                max_tokens=2500,
                response_format="json",
            )

        # Assert
        assert result["content"] == '{"is_relevant": true, "confidence_score": 92}'
        assert result["tokens_input"] == 1500
        assert result["tokens_output"] == 200

        # Verify API call
        mock_post.assert_called_once()
        call_args = mock_post.call_args[1]
        assert call_args["json"]["model"] == "llama3.2"
        assert call_args["json"]["format"] == "json"
        assert call_args["json"]["options"]["temperature"] == 0.3

    @pytest.mark.asyncio
    async def test_chat_completion_without_json_format(self) -> None:
        """Test Ollama chat completion without JSON format."""
        # Arrange
        client = OllamaClient(model_name="llama3.2", api_endpoint="http://iw-dev-01:11434")

        mock_response_data = {
            "message": {"content": "Plain text response"},
            "prompt_eval_count": 100,
            "eval_count": 50,
        }

        mock_response = Mock(spec=Response)
        mock_response.json.return_value = mock_response_data
        mock_response.raise_for_status = Mock()

        with patch.object(client.client, "post", return_value=mock_response) as mock_post:
            # Act
            result = await client.chat_completion(
                messages=[{"role": "user", "content": "Test"}],
                response_format="text",
            )

        # Assert
        assert result["content"] == "Plain text response"
        call_args = mock_post.call_args[1]
        assert "format" not in call_args["json"]

    @pytest.mark.asyncio
    async def test_chat_completion_handles_missing_token_counts(self) -> None:
        """Test Ollama client handles missing token count fields gracefully."""
        # Arrange
        client = OllamaClient(model_name="llama3.2", api_endpoint="http://iw-dev-01:11434")

        mock_response_data = {"message": {"content": "Response without token counts"}}

        mock_response = Mock(spec=Response)
        mock_response.json.return_value = mock_response_data
        mock_response.raise_for_status = Mock()

        with patch.object(client.client, "post", return_value=mock_response):
            # Act
            result = await client.chat_completion(messages=[{"role": "user", "content": "Test"}])

        # Assert
        assert result["tokens_input"] == 0
        assert result["tokens_output"] == 0


class TestOpenAIClient:
    """Test suite for OpenAI LLM client."""

    @pytest.mark.asyncio
    async def test_chat_completion_success(self) -> None:
        """Test successful OpenAI chat completion."""
        # Arrange
        with patch.dict("os.environ", {"OPENAI_API_KEY": "test-key"}):
            client = OpenAIClient(model_name="gpt-4o-mini", api_key_env_var="OPENAI_API_KEY")

        mock_response = Mock()
        mock_response.choices = [
            Mock(message=Mock(content='{"is_relevant": true, "confidence_score": 95}'))
        ]
        mock_response.usage = Mock(prompt_tokens=2000, completion_tokens=300)

        # OpenAI client.chat.completions.create is async, so mock must be AsyncMock
        with patch.object(
            client.client.chat.completions, "create", new=AsyncMock(return_value=mock_response)
        ):
            # Act
            result = await client.chat_completion(
                messages=[{"role": "user", "content": "Test prompt"}],
                temperature=0.3,
                max_tokens=2500,
                response_format="json",
            )

        # Assert
        assert result["content"] == '{"is_relevant": true, "confidence_score": 95}'
        assert result["tokens_input"] == 2000
        assert result["tokens_output"] == 300

    @pytest.mark.asyncio
    async def test_chat_completion_with_json_mode(self) -> None:
        """Test OpenAI chat completion with JSON mode."""
        # Arrange
        with patch.dict("os.environ", {"OPENAI_API_KEY": "test-key"}):
            client = OpenAIClient(model_name="gpt-4o-mini", api_key_env_var="OPENAI_API_KEY")

        mock_response = Mock()
        mock_response.choices = [Mock(message=Mock(content='{"test": "json"}'))]
        mock_response.usage = Mock(prompt_tokens=100, completion_tokens=50)

        with patch.object(
            client.client.chat.completions, "create", new=AsyncMock(return_value=mock_response)
        ) as mock_create:
            # Act
            await client.chat_completion(
                messages=[{"role": "user", "content": "Test"}],
                response_format="json",
            )

        # Assert
        call_args = mock_create.call_args[1]
        assert call_args["response_format"] == {"type": "json_object"}

    @pytest.mark.asyncio
    async def test_chat_completion_missing_api_key_raises_error(self) -> None:
        """Test OpenAI client raises error when API key missing."""
        # Arrange/Act/Assert
        with patch.dict("os.environ", {}, clear=True):
            with pytest.raises(ValueError, match="API key not found"):
                OpenAIClient(model_name="gpt-4o-mini", api_key_env_var="OPENAI_API_KEY")


class TestAnthropicClient:
    """Test suite for Anthropic LLM client."""

    @pytest.mark.asyncio
    async def test_chat_completion_success(self) -> None:
        """Test successful Anthropic chat completion."""
        # Arrange
        with patch.dict("os.environ", {"ANTHROPIC_API_KEY": "test-key"}):
            client = AnthropicClient(
                model_name="claude-3-haiku", api_key_env_var="ANTHROPIC_API_KEY"
            )

        mock_response = Mock()
        mock_response.content = [Mock(text='{"is_relevant": false, "confidence_score": 88}')]
        mock_response.usage = Mock(input_tokens=1800, output_tokens=250)

        # Anthropic client.messages.create is async, so mock must be AsyncMock
        with patch.object(
            client.client.messages, "create", new=AsyncMock(return_value=mock_response)
        ):
            # Act
            result = await client.chat_completion(
                messages=[{"role": "user", "content": "Test prompt"}],
                temperature=0.3,
                max_tokens=2500,
            )

        # Assert
        assert result["content"] == '{"is_relevant": false, "confidence_score": 88}'
        assert result["tokens_input"] == 1800
        assert result["tokens_output"] == 250

    @pytest.mark.asyncio
    async def test_chat_completion_converts_message_format(self) -> None:
        """Test Anthropic client converts message format correctly."""
        # Arrange
        with patch.dict("os.environ", {"ANTHROPIC_API_KEY": "test-key"}):
            client = AnthropicClient(
                model_name="claude-3-haiku", api_key_env_var="ANTHROPIC_API_KEY"
            )

        mock_response = Mock()
        mock_response.content = [Mock(text="Response")]
        mock_response.usage = Mock(input_tokens=100, output_tokens=50)

        with patch.object(
            client.client.messages, "create", new=AsyncMock(return_value=mock_response)
        ) as mock_create:
            # Act
            await client.chat_completion(
                messages=[
                    {"role": "system", "content": "You are helpful"},
                    {"role": "user", "content": "Test"},
                ]
            )

        # Assert
        call_args = mock_create.call_args[1]
        assert call_args["system"] == "You are helpful"
        assert call_args["messages"] == [{"role": "user", "content": "Test"}]

    @pytest.mark.asyncio
    async def test_chat_completion_missing_api_key_raises_error(self) -> None:
        """Test Anthropic client raises error when API key missing."""
        # Arrange/Act/Assert
        with patch.dict("os.environ", {}, clear=True):
            with pytest.raises(ValueError, match="API key not found"):
                AnthropicClient(model_name="claude-3-haiku", api_key_env_var="ANTHROPIC_API_KEY")
