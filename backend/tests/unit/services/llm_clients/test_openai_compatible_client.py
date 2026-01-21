"""
Unit tests for OpenAICompatibleClient class.

Tests the generic OpenAI-compatible LLM client for Cerebras, Groq, etc.
All tests use mocked HTTP responses - no real API calls.
"""

from collections.abc import Generator
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.services.llm_clients.openai_compatible_client import (
    OpenAICompatibleClient,
    ProviderError,
    RateLimitExceededError,
)


class MockRateLimitError(Exception):
    """
    Mock RateLimitError for testing.

    Used to simulate OpenAI's RateLimitError without needing the actual
    httpx.Response objects. We patch the module's reference to use this class.
    """

    def __init__(self, message: str = "Rate limit exceeded") -> None:
        self.message = message
        super().__init__(message)

    def __str__(self) -> str:
        return self.message


@pytest.fixture(autouse=True)
def patch_rate_limit_error() -> Generator[None, None, None]:
    """
    Automatically patch OpenAIRateLimitError for all tests.

    The openai library's RateLimitError requires specific httpx.Response objects
    that are difficult to construct in tests. This fixture patches it with our
    mock that properly inherits from Exception.
    """
    with patch(
        "app.services.llm_clients.openai_compatible_client.OpenAIRateLimitError",
        MockRateLimitError,
    ):
        yield


@pytest.fixture
def mock_env_vars(monkeypatch: pytest.MonkeyPatch) -> None:
    """Set up mock environment variables for API keys."""
    monkeypatch.setenv("TEST_API_KEY", "test-api-key-12345")
    monkeypatch.setenv("CEREBRAS_API_KEY", "cerebras-test-key")
    monkeypatch.setenv("GROQ_API_KEY", "groq-test-key")


@pytest.fixture
def mock_openai_response() -> MagicMock:
    """Create a mock OpenAI API response."""
    mock_choice = MagicMock()
    mock_choice.message.content = '{"result": "test response"}'

    mock_usage = MagicMock()
    mock_usage.prompt_tokens = 100
    mock_usage.completion_tokens = 50

    mock_response = MagicMock()
    mock_response.choices = [mock_choice]
    mock_response.usage = mock_usage

    return mock_response


class TestOpenAICompatibleClientInit:
    """Tests for OpenAICompatibleClient initialization."""

    @pytest.fixture(autouse=True)
    def reset_registry(self) -> None:
        """Reset registry before each test to ensure clean state."""
        from app.services.llm_clients.rate_limiter_registry import reset_all_limiters

        reset_all_limiters()
        yield
        reset_all_limiters()

    def test_init_missing_api_key_raises_error(self) -> None:
        """Test that missing API key raises ValueError."""
        with pytest.raises(ValueError, match="API key not found"):
            OpenAICompatibleClient(
                model_name="llama3.1-8b",
                api_key_env_var="NONEXISTENT_API_KEY",
                base_url="https://api.test.com/v1",
            )

    def test_init_sets_model_name(self, mock_env_vars: None) -> None:
        """Test that model name is set correctly."""
        client = OpenAICompatibleClient(
            model_name="llama3.1-8b",
            api_key_env_var="TEST_API_KEY",
            base_url="https://api.test.com/v1",
        )
        assert client.model_name == "llama3.1-8b"

    def test_init_sets_base_url(self, mock_env_vars: None) -> None:
        """Test that base URL is set correctly."""
        client = OpenAICompatibleClient(
            model_name="llama3.1-8b",
            api_key_env_var="TEST_API_KEY",
            base_url="https://api.cerebras.ai/v1",
        )
        assert client.base_url == "https://api.cerebras.ai/v1"

    def test_init_sets_provider_name(self, mock_env_vars: None) -> None:
        """Test that provider name is set correctly."""
        client = OpenAICompatibleClient(
            model_name="llama3.1-8b",
            api_key_env_var="TEST_API_KEY",
            base_url="https://api.test.com/v1",
            provider_name="cerebras",
        )
        assert client.provider_name == "cerebras"

    def test_init_default_provider_name(self, mock_env_vars: None) -> None:
        """Test that default provider name is 'unknown'."""
        client = OpenAICompatibleClient(
            model_name="llama3.1-8b",
            api_key_env_var="TEST_API_KEY",
            base_url="https://api.test.com/v1",
        )
        assert client.provider_name == "unknown"

    def test_init_sets_rate_limit_rpm(self, mock_env_vars: None) -> None:
        """Test that rate limit RPM is set correctly."""
        client = OpenAICompatibleClient(
            model_name="llama3.1-8b",
            api_key_env_var="TEST_API_KEY",
            base_url="https://api.test.com/v1",
            rate_limit_rpm=30,
        )
        assert client.rate_limiter.rpm == 30

    def test_init_default_rate_limit_rpm(self, mock_env_vars: None) -> None:
        """Test that default rate limit RPM is 25."""
        client = OpenAICompatibleClient(
            model_name="llama3.1-8b",
            api_key_env_var="TEST_API_KEY",
            base_url="https://api.test.com/v1",
        )
        assert client.rate_limiter.rpm == 25

    def test_init_creates_openai_client(self, mock_env_vars: None) -> None:
        """Test that AsyncOpenAI client is created with correct base_url."""
        with patch("app.services.llm_clients.openai_compatible_client.AsyncOpenAI") as mock_openai:
            OpenAICompatibleClient(
                model_name="llama3.1-8b",
                api_key_env_var="TEST_API_KEY",
                base_url="https://api.cerebras.ai/v1",
            )
            mock_openai.assert_called_once_with(
                api_key="test-api-key-12345",
                base_url="https://api.cerebras.ai/v1",
            )


class TestOpenAICompatibleClientChatCompletion:
    """Tests for chat_completion method."""

    @pytest.mark.asyncio
    async def test_chat_completion_success(
        self, mock_env_vars: None, mock_openai_response: MagicMock
    ) -> None:
        """Test successful chat completion with mocked response."""
        with patch("app.services.llm_clients.openai_compatible_client.AsyncOpenAI") as mock_openai:
            mock_client = AsyncMock()
            mock_client.chat.completions.create = AsyncMock(return_value=mock_openai_response)
            mock_openai.return_value = mock_client

            client = OpenAICompatibleClient(
                model_name="llama3.1-8b",
                api_key_env_var="TEST_API_KEY",
                base_url="https://api.test.com/v1",
                rate_limit_rpm=100,  # High limit to avoid rate limiting
            )

            result = await client.chat_completion(
                messages=[{"role": "user", "content": "test prompt"}]
            )

            assert result["content"] == '{"result": "test response"}'
            assert result["tokens_input"] == 100
            assert result["tokens_output"] == 50

    @pytest.mark.asyncio
    async def test_chat_completion_passes_correct_parameters(
        self, mock_env_vars: None, mock_openai_response: MagicMock
    ) -> None:
        """Test that chat completion passes correct parameters to API."""
        with patch("app.services.llm_clients.openai_compatible_client.AsyncOpenAI") as mock_openai:
            mock_client = AsyncMock()
            mock_client.chat.completions.create = AsyncMock(return_value=mock_openai_response)
            mock_openai.return_value = mock_client

            client = OpenAICompatibleClient(
                model_name="llama-3.3-70b",
                api_key_env_var="TEST_API_KEY",
                base_url="https://api.cerebras.ai/v1",
                rate_limit_rpm=100,
            )

            await client.chat_completion(
                messages=[{"role": "user", "content": "test"}],
                temperature=0.5,
                max_tokens=1000,
                response_format="json",
            )

            mock_client.chat.completions.create.assert_called_once_with(
                model="llama-3.3-70b",
                messages=[{"role": "user", "content": "test"}],
                temperature=0.5,
                max_tokens=1000,
                response_format={"type": "json_object"},
            )

    @pytest.mark.asyncio
    async def test_chat_completion_text_mode(
        self, mock_env_vars: None, mock_openai_response: MagicMock
    ) -> None:
        """Test chat completion in text mode (no JSON format)."""
        with patch("app.services.llm_clients.openai_compatible_client.AsyncOpenAI") as mock_openai:
            mock_client = AsyncMock()
            mock_client.chat.completions.create = AsyncMock(return_value=mock_openai_response)
            mock_openai.return_value = mock_client

            client = OpenAICompatibleClient(
                model_name="llama3.1-8b",
                api_key_env_var="TEST_API_KEY",
                base_url="https://api.test.com/v1",
                rate_limit_rpm=100,
            )

            await client.chat_completion(
                messages=[{"role": "user", "content": "test"}],
                response_format="text",
            )

            # Verify response_format is NOT passed for text mode
            call_kwargs = mock_client.chat.completions.create.call_args.kwargs
            assert "response_format" not in call_kwargs

    @pytest.mark.asyncio
    async def test_chat_completion_acquires_rate_limit_token(
        self, mock_env_vars: None, mock_openai_response: MagicMock
    ) -> None:
        """Test that chat completion acquires a rate limit token before request."""
        with patch("app.services.llm_clients.openai_compatible_client.AsyncOpenAI") as mock_openai:
            mock_client = AsyncMock()
            mock_client.chat.completions.create = AsyncMock(return_value=mock_openai_response)
            mock_openai.return_value = mock_client

            client = OpenAICompatibleClient(
                model_name="llama3.1-8b",
                api_key_env_var="TEST_API_KEY",
                base_url="https://api.test.com/v1",
                rate_limit_rpm=10,
            )

            initial_tokens = client.rate_limiter.available_tokens()

            await client.chat_completion(
                messages=[{"role": "user", "content": "test"}]
            )

            assert client.rate_limiter.available_tokens() < initial_tokens


class TestOpenAICompatibleClientRateLimitHandling:
    """Tests for rate limit (429) error handling with exponential backoff."""

    @pytest.mark.asyncio
    async def test_exponential_backoff_on_429(
        self, mock_env_vars: None, mock_openai_response: MagicMock
    ) -> None:
        """Test exponential backoff when receiving 429 errors."""
        call_count = 0

        async def mock_create(**kwargs: Any) -> MagicMock:
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                # Simulate 429 rate limit error
                raise MockRateLimitError("Rate limit exceeded")
            return mock_openai_response

        with patch("app.services.llm_clients.openai_compatible_client.AsyncOpenAI") as mock_openai:
            mock_client = AsyncMock()
            mock_client.chat.completions.create = mock_create
            mock_openai.return_value = mock_client

            client = OpenAICompatibleClient(
                model_name="llama3.1-8b",
                api_key_env_var="TEST_API_KEY",
                base_url="https://api.test.com/v1",
                rate_limit_rpm=100,
                max_retries=3,
                backoff_base=1.0,  # Small base for faster test
            )

            with patch("asyncio.sleep", new_callable=AsyncMock) as mock_sleep:
                result = await client.chat_completion(
                    messages=[{"role": "user", "content": "test"}]
                )

                # Verify backoff sleep was called
                assert mock_sleep.call_count == 2
                assert result["content"] == '{"result": "test response"}'

    @pytest.mark.asyncio
    async def test_raises_rate_limit_exceeded_after_max_retries(
        self, mock_env_vars: None
    ) -> None:
        """Test that RateLimitExceededError is raised after max retries."""
        async def mock_create(**kwargs: Any) -> MagicMock:
            raise MockRateLimitError("Rate limit exceeded")

        with patch("app.services.llm_clients.openai_compatible_client.AsyncOpenAI") as mock_openai:
            mock_client = AsyncMock()
            mock_client.chat.completions.create = mock_create
            mock_openai.return_value = mock_client

            client = OpenAICompatibleClient(
                model_name="llama3.1-8b",
                api_key_env_var="TEST_API_KEY",
                base_url="https://api.test.com/v1",
                rate_limit_rpm=100,
                max_retries=3,
                backoff_base=1.0,
            )

            with patch("asyncio.sleep", new_callable=AsyncMock):
                with pytest.raises(RateLimitExceededError, match="Rate limit exceeded"):
                    await client.chat_completion(
                        messages=[{"role": "user", "content": "test"}]
                    )

    @pytest.mark.asyncio
    async def test_backoff_timing_increases_exponentially(
        self, mock_env_vars: None
    ) -> None:
        """Test that backoff timing increases exponentially."""
        call_count = 0

        async def mock_create(**kwargs: Any) -> MagicMock:
            nonlocal call_count
            call_count += 1
            if call_count < 4:
                raise MockRateLimitError("Rate limit exceeded")
            raise RuntimeError("Should not reach here")

        with patch("app.services.llm_clients.openai_compatible_client.AsyncOpenAI") as mock_openai:
            mock_client = AsyncMock()
            mock_client.chat.completions.create = mock_create
            mock_openai.return_value = mock_client

            client = OpenAICompatibleClient(
                model_name="llama3.1-8b",
                api_key_env_var="TEST_API_KEY",
                base_url="https://api.test.com/v1",
                rate_limit_rpm=100,
                max_retries=3,
                backoff_base=2.0,
            )

            sleep_calls: list[float] = []

            async def capture_sleep(seconds: float) -> None:
                sleep_calls.append(seconds)

            with patch("asyncio.sleep", new_callable=AsyncMock) as mock_sleep:
                mock_sleep.side_effect = capture_sleep

                with pytest.raises(RateLimitExceededError):
                    await client.chat_completion(
                        messages=[{"role": "user", "content": "test"}]
                    )

                # With max_retries=3, we have 3 attempts:
                # - Attempt 0: fails, sleep before retry
                # - Attempt 1: fails, sleep before retry
                # - Attempt 2: fails, raise exception (no sleep after)
                # So we should have 2 sleep calls
                assert len(sleep_calls) == 2
                # First wait: 2^0 = 1 + jitter (0-1)
                assert 1.0 <= sleep_calls[0] <= 2.0
                # Second wait: 2^1 = 2 + jitter (0-1)
                assert 2.0 <= sleep_calls[1] <= 3.0


class TestOpenAICompatibleClientHealthCheck:
    """Tests for health_check method."""

    @pytest.mark.asyncio
    async def test_health_check_success(
        self, mock_env_vars: None, mock_openai_response: MagicMock
    ) -> None:
        """Test health check returns healthy status."""
        with patch("app.services.llm_clients.openai_compatible_client.AsyncOpenAI") as mock_openai:
            mock_client = AsyncMock()
            mock_client.chat.completions.create = AsyncMock(return_value=mock_openai_response)
            mock_openai.return_value = mock_client

            client = OpenAICompatibleClient(
                model_name="llama3.1-8b",
                api_key_env_var="TEST_API_KEY",
                base_url="https://api.test.com/v1",
                provider_name="cerebras",
            )

            result = await client.health_check()

            assert result["healthy"] is True
            assert result["provider"] == "cerebras"
            assert "latency_ms" in result
            assert isinstance(result["latency_ms"], int)

    @pytest.mark.asyncio
    async def test_health_check_failure(self, mock_env_vars: None) -> None:
        """Test health check handles provider errors gracefully."""
        with patch("app.services.llm_clients.openai_compatible_client.AsyncOpenAI") as mock_openai:
            mock_client = AsyncMock()
            mock_client.chat.completions.create = AsyncMock(
                side_effect=Exception("Connection refused")
            )
            mock_openai.return_value = mock_client

            client = OpenAICompatibleClient(
                model_name="llama3.1-8b",
                api_key_env_var="TEST_API_KEY",
                base_url="https://api.test.com/v1",
                provider_name="cerebras",
            )

            result = await client.health_check()

            assert result["healthy"] is False
            assert result["provider"] == "cerebras"
            assert "error" in result
            assert "Connection refused" in result["error"]

    @pytest.mark.asyncio
    async def test_health_check_uses_minimal_request(
        self, mock_env_vars: None, mock_openai_response: MagicMock
    ) -> None:
        """Test that health check uses minimal token request."""
        with patch("app.services.llm_clients.openai_compatible_client.AsyncOpenAI") as mock_openai:
            mock_client = AsyncMock()
            mock_client.chat.completions.create = AsyncMock(return_value=mock_openai_response)
            mock_openai.return_value = mock_client

            client = OpenAICompatibleClient(
                model_name="llama3.1-8b",
                api_key_env_var="TEST_API_KEY",
                base_url="https://api.test.com/v1",
            )

            await client.health_check()

            # Verify minimal request (1 max_token)
            call_kwargs = mock_client.chat.completions.create.call_args.kwargs
            assert call_kwargs["max_tokens"] == 1
            assert call_kwargs["messages"] == [{"role": "user", "content": "ping"}]


class TestOpenAICompatibleClientLangfuseIntegration:
    """Tests for Langfuse observability integration."""

    @pytest.mark.asyncio
    async def test_langfuse_trace_created(
        self, mock_env_vars: None, mock_openai_response: MagicMock
    ) -> None:
        """Test that Langfuse trace is created for requests."""
        mock_langfuse = MagicMock()
        mock_trace = MagicMock()
        mock_generation = MagicMock()
        mock_langfuse.trace.return_value = mock_trace
        mock_trace.generation.return_value = mock_generation

        with patch("app.services.llm_clients.openai_compatible_client.AsyncOpenAI") as mock_openai:
            mock_client = AsyncMock()
            mock_client.chat.completions.create = AsyncMock(return_value=mock_openai_response)
            mock_openai.return_value = mock_client

            client = OpenAICompatibleClient(
                model_name="llama3.1-8b",
                api_key_env_var="TEST_API_KEY",
                base_url="https://api.test.com/v1",
                provider_name="cerebras",
                langfuse_client=mock_langfuse,
                rate_limit_rpm=100,
            )

            await client.chat_completion(
                messages=[{"role": "user", "content": "test"}]
            )

            # Verify trace was created
            mock_langfuse.trace.assert_called_once()
            trace_call = mock_langfuse.trace.call_args
            assert trace_call.kwargs["name"] == "llm-cerebras"
            assert trace_call.kwargs["metadata"]["provider"] == "cerebras"
            assert trace_call.kwargs["metadata"]["model"] == "llama3.1-8b"

    @pytest.mark.asyncio
    async def test_langfuse_generation_recorded(
        self, mock_env_vars: None, mock_openai_response: MagicMock
    ) -> None:
        """Test that Langfuse generation is recorded with token usage."""
        mock_langfuse = MagicMock()
        mock_trace = MagicMock()
        mock_generation = MagicMock()
        mock_langfuse.trace.return_value = mock_trace
        mock_trace.generation.return_value = mock_generation

        with patch("app.services.llm_clients.openai_compatible_client.AsyncOpenAI") as mock_openai:
            mock_client = AsyncMock()
            mock_client.chat.completions.create = AsyncMock(return_value=mock_openai_response)
            mock_openai.return_value = mock_client

            client = OpenAICompatibleClient(
                model_name="llama3.1-8b",
                api_key_env_var="TEST_API_KEY",
                base_url="https://api.test.com/v1",
                langfuse_client=mock_langfuse,
                rate_limit_rpm=100,
            )

            await client.chat_completion(
                messages=[{"role": "user", "content": "test"}]
            )

            # Verify generation end was called with usage
            mock_generation.end.assert_called_once()
            end_call = mock_generation.end.call_args
            assert end_call.kwargs["output"] == '{"result": "test response"}'
            assert end_call.kwargs["usage"]["input"] == 100
            assert end_call.kwargs["usage"]["output"] == 50

    @pytest.mark.asyncio
    async def test_langfuse_error_logged(self, mock_env_vars: None) -> None:
        """Test that Langfuse logs errors correctly."""
        mock_langfuse = MagicMock()
        mock_trace = MagicMock()
        mock_generation = MagicMock()
        mock_langfuse.trace.return_value = mock_trace
        mock_trace.generation.return_value = mock_generation

        with patch("app.services.llm_clients.openai_compatible_client.AsyncOpenAI") as mock_openai:
            mock_client = AsyncMock()
            mock_client.chat.completions.create = AsyncMock(
                side_effect=Exception("API Error")
            )
            mock_openai.return_value = mock_client

            client = OpenAICompatibleClient(
                model_name="llama3.1-8b",
                api_key_env_var="TEST_API_KEY",
                base_url="https://api.test.com/v1",
                langfuse_client=mock_langfuse,
                rate_limit_rpm=100,
            )

            with pytest.raises(ProviderError):
                await client.chat_completion(
                    messages=[{"role": "user", "content": "test"}]
                )

            # Verify error was logged
            mock_generation.end.assert_called_once()
            end_call = mock_generation.end.call_args
            assert end_call.kwargs["level"] == "ERROR"
            assert "API Error" in end_call.kwargs["status_message"]

    @pytest.mark.asyncio
    async def test_works_without_langfuse(
        self, mock_env_vars: None, mock_openai_response: MagicMock
    ) -> None:
        """Test that client works correctly without Langfuse client."""
        with patch("app.services.llm_clients.openai_compatible_client.AsyncOpenAI") as mock_openai:
            mock_client = AsyncMock()
            mock_client.chat.completions.create = AsyncMock(return_value=mock_openai_response)
            mock_openai.return_value = mock_client

            client = OpenAICompatibleClient(
                model_name="llama3.1-8b",
                api_key_env_var="TEST_API_KEY",
                base_url="https://api.test.com/v1",
                langfuse_client=None,  # No Langfuse
                rate_limit_rpm=100,
            )

            result = await client.chat_completion(
                messages=[{"role": "user", "content": "test"}]
            )

            # Should work without error
            assert result["content"] == '{"result": "test response"}'


class TestOpenAICompatibleClientErrors:
    """Tests for error handling."""

    @pytest.mark.asyncio
    async def test_provider_error_on_api_failure(self, mock_env_vars: None) -> None:
        """Test that ProviderError is raised on API failure."""
        with patch("app.services.llm_clients.openai_compatible_client.AsyncOpenAI") as mock_openai:
            mock_client = AsyncMock()
            mock_client.chat.completions.create = AsyncMock(
                side_effect=Exception("Internal server error")
            )
            mock_openai.return_value = mock_client

            client = OpenAICompatibleClient(
                model_name="llama3.1-8b",
                api_key_env_var="TEST_API_KEY",
                base_url="https://api.test.com/v1",
                rate_limit_rpm=100,
            )

            with pytest.raises(ProviderError, match="Internal server error"):
                await client.chat_completion(
                    messages=[{"role": "user", "content": "test"}]
                )

    @pytest.mark.asyncio
    async def test_api_key_not_logged(self, mock_env_vars: None) -> None:
        """Test that API key is not included in error messages."""
        with patch("app.services.llm_clients.openai_compatible_client.AsyncOpenAI") as mock_openai:
            mock_client = AsyncMock()
            mock_client.chat.completions.create = AsyncMock(
                side_effect=Exception("Auth failed")
            )
            mock_openai.return_value = mock_client

            client = OpenAICompatibleClient(
                model_name="llama3.1-8b",
                api_key_env_var="TEST_API_KEY",
                base_url="https://api.test.com/v1",
                rate_limit_rpm=100,
            )

            try:
                await client.chat_completion(
                    messages=[{"role": "user", "content": "test"}]
                )
            except ProviderError as e:
                # API key should not appear in error
                assert "test-api-key-12345" not in str(e)


class TestOpenAICompatibleClientSharedRateLimiter:
    """Tests for shared rate limiter integration (F112)."""

    @pytest.fixture(autouse=True)
    def reset_registry(self) -> None:
        """Reset registry before each test."""
        from app.services.llm_clients.rate_limiter_registry import reset_all_limiters

        reset_all_limiters()
        yield
        reset_all_limiters()

    def test_client_uses_shared_rate_limiter(self, mock_env_vars: None) -> None:
        """Client should use rate limiter from registry."""
        with patch(
            "app.services.llm_clients.openai_compatible_client.AsyncOpenAI"
        ):
            from app.services.llm_clients.openai_compatible_client import (
                OpenAICompatibleClient,
            )
            from app.services.llm_clients.rate_limiter_registry import get_rate_limiter

            client = OpenAICompatibleClient(
                model_name="llama-3.3-70b",
                api_key_env_var="CEREBRAS_API_KEY",
                base_url="https://api.cerebras.ai/v1",
                rate_limit_rpm=25,
                provider_name="cerebras",
            )

            # Get limiter from registry
            registry_limiter = get_rate_limiter("cerebras", 25)

            # Client should use same limiter
            assert client.rate_limiter is registry_limiter

    def test_multiple_clients_share_rate_limiter(self, mock_env_vars: None) -> None:
        """Multiple clients for same provider share rate limiter."""
        with patch(
            "app.services.llm_clients.openai_compatible_client.AsyncOpenAI"
        ):
            from app.services.llm_clients.openai_compatible_client import (
                OpenAICompatibleClient,
            )

            client1 = OpenAICompatibleClient(
                model_name="llama-3.3-70b",
                api_key_env_var="CEREBRAS_API_KEY",
                base_url="https://api.cerebras.ai/v1",
                rate_limit_rpm=25,
                provider_name="cerebras",
            )

            client2 = OpenAICompatibleClient(
                model_name="llama-3.3-70b",
                api_key_env_var="CEREBRAS_API_KEY",
                base_url="https://api.cerebras.ai/v1",
                rate_limit_rpm=25,
                provider_name="cerebras",
            )

            assert client1.rate_limiter is client2.rate_limiter

    def test_different_providers_get_different_limiters(self, mock_env_vars: None) -> None:
        """Different providers should get different rate limiters."""
        with patch(
            "app.services.llm_clients.openai_compatible_client.AsyncOpenAI"
        ):
            from app.services.llm_clients.openai_compatible_client import (
                OpenAICompatibleClient,
            )

            cerebras_client = OpenAICompatibleClient(
                model_name="llama-3.3-70b",
                api_key_env_var="CEREBRAS_API_KEY",
                base_url="https://api.cerebras.ai/v1",
                rate_limit_rpm=25,
                provider_name="cerebras",
            )

            groq_client = OpenAICompatibleClient(
                model_name="llama-3.1-8b-instant",
                api_key_env_var="GROQ_API_KEY",
                base_url="https://api.groq.com/openai/v1",
                rate_limit_rpm=30,
                provider_name="groq",
            )

            # Different providers = different limiters
            assert cerebras_client.rate_limiter is not groq_client.rate_limiter
            assert cerebras_client.rate_limiter.rpm == 25
            assert groq_client.rate_limiter.rpm == 30


class TestOpenAICompatibleClientProviders:
    """Tests for specific provider configurations."""

    @pytest.mark.asyncio
    async def test_cerebras_configuration(
        self, mock_env_vars: None, mock_openai_response: MagicMock
    ) -> None:
        """Test client configured for Cerebras."""
        from app.services.llm_clients.rate_limiter_registry import reset_all_limiters

        reset_all_limiters()

        with patch("app.services.llm_clients.openai_compatible_client.AsyncOpenAI") as mock_openai:
            mock_client = AsyncMock()
            mock_client.chat.completions.create = AsyncMock(return_value=mock_openai_response)
            mock_openai.return_value = mock_client

            client = OpenAICompatibleClient(
                model_name="llama-3.3-70b",
                api_key_env_var="CEREBRAS_API_KEY",
                base_url="https://api.cerebras.ai/v1",
                rate_limit_rpm=25,
                provider_name="cerebras",
            )

            result = await client.chat_completion(
                messages=[{"role": "user", "content": "test"}]
            )

            assert result is not None
            mock_openai.assert_called_with(
                api_key="cerebras-test-key",
                base_url="https://api.cerebras.ai/v1",
            )

        reset_all_limiters()

    @pytest.mark.asyncio
    async def test_groq_configuration(
        self, mock_env_vars: None, mock_openai_response: MagicMock
    ) -> None:
        """Test client configured for Groq."""
        from app.services.llm_clients.rate_limiter_registry import reset_all_limiters

        reset_all_limiters()

        with patch("app.services.llm_clients.openai_compatible_client.AsyncOpenAI") as mock_openai:
            mock_client = AsyncMock()
            mock_client.chat.completions.create = AsyncMock(return_value=mock_openai_response)
            mock_openai.return_value = mock_client

            client = OpenAICompatibleClient(
                model_name="llama-3.1-8b-instant",
                api_key_env_var="GROQ_API_KEY",
                base_url="https://api.groq.com/openai/v1",
                rate_limit_rpm=25,
                provider_name="groq",
            )

            result = await client.chat_completion(
                messages=[{"role": "user", "content": "test"}]
            )

            assert result is not None
            mock_openai.assert_called_with(
                api_key="groq-test-key",
                base_url="https://api.groq.com/openai/v1",
            )

        reset_all_limiters()
