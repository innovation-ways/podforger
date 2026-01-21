"""
OpenAI-Compatible LLM Client.

Generic client for OpenAI-compatible APIs including Cerebras, Groq,
Together AI, DeepInfra, and any provider implementing the OpenAI
Chat Completions API standard.

Features:
- Custom base_url for any OpenAI-compatible provider
- Built-in rate limiting with token bucket algorithm
- Exponential backoff on 429 errors
- Langfuse tracing for observability
- Health check endpoint
"""

import asyncio
import os
import random
import time
from typing import Any

import structlog
from openai import AsyncOpenAI
from openai import RateLimitError as OpenAIRateLimitError

from app.services.llm_clients.rate_limiter_registry import get_rate_limiter

logger = structlog.get_logger(__name__)


class RateLimitExceededError(Exception):
    """
    Raised when rate limit exceeded after max retries.

    This error indicates that the client has exhausted all retry attempts
    after receiving 429 (Too Many Requests) errors from the provider.
    Calling services should catch this and potentially fall back to another provider.
    """

    pass


class ProviderError(Exception):
    """
    Raised when provider returns non-retryable error.

    This includes errors like authentication failures, invalid requests,
    server errors, and other non-rate-limit errors. Retrying is unlikely
    to succeed without addressing the underlying issue.
    """

    pass


class OpenAICompatibleClient:
    """
    Generic client for OpenAI-compatible APIs.

    Supports Cerebras, Groq, Together AI, DeepInfra, and any provider
    implementing the OpenAI Chat Completions API standard.

    Features:
    - Custom base_url for any compatible provider
    - Built-in rate limiting with token bucket algorithm
    - Exponential backoff on 429 errors
    - Langfuse tracing for observability
    - Health check endpoint

    Example:
        client = OpenAICompatibleClient(
            model_name="llama-3.3-70b",
            api_key_env_var="CEREBRAS_API_KEY",
            base_url="https://api.cerebras.ai/v1",
            rate_limit_rpm=25,
            provider_name="cerebras",
        )

        result = await client.chat_completion(
            messages=[{"role": "user", "content": "Hello!"}],
            response_format="json",
        )
    """

    def __init__(
        self,
        model_name: str,
        api_key_env_var: str,
        base_url: str,
        rate_limit_rpm: int = 25,
        provider_name: str = "unknown",
        langfuse_client: Any | None = None,
        max_retries: int = 3,
        backoff_base: float = 2.0,
    ) -> None:
        """
        Initialize OpenAI-compatible client.

        Args:
            model_name: Model identifier (e.g., 'llama-3.3-70b', 'llama-3.1-8b-instant')
            api_key_env_var: Environment variable containing API key (e.g., 'CEREBRAS_API_KEY')
            base_url: Provider API base URL (e.g., 'https://api.cerebras.ai/v1')
            rate_limit_rpm: Requests per minute limit (default: 25)
            provider_name: Human-readable provider name for logging (e.g., 'cerebras', 'groq')
            langfuse_client: Optional Langfuse client for tracing
            max_retries: Maximum retries on rate limit errors (default: 3)
            backoff_base: Base for exponential backoff calculation (default: 2.0)

        Raises:
            ValueError: If API key environment variable is not set
        """
        self.model_name = model_name
        self.base_url = base_url
        self.provider_name = provider_name
        self.max_retries = max_retries
        self.backoff_base = backoff_base
        self.langfuse = langfuse_client

        # Get API key from environment variable
        api_key = os.getenv(api_key_env_var)
        if not api_key:
            logger.error(
                "api_key_not_found",
                env_var=api_key_env_var,
                provider=provider_name,
            )
            raise ValueError(
                f"API key not found in environment variable: {api_key_env_var}"
            )

        # Initialize OpenAI client with custom base URL
        self.client = AsyncOpenAI(
            api_key=api_key,
            base_url=base_url,
        )

        # Initialize rate limiter from global registry (F112)
        # This ensures all clients for the same provider share a rate limiter
        self.rate_limiter = get_rate_limiter(
            provider_name=provider_name,
            rpm=rate_limit_rpm,
        )

        logger.info(
            "openai_compatible_client_initialized",
            provider=provider_name,
            model=model_name,
            base_url=base_url,
            rate_limit_rpm=rate_limit_rpm,
        )

    async def chat_completion(
        self,
        messages: list[dict[str, str]],
        temperature: float = 0.3,
        max_tokens: int = 2500,
        response_format: str = "json",
    ) -> dict[str, Any]:
        """
        Call chat completion API with rate limiting and backoff.

        Args:
            messages: List of message dicts with 'role' and 'content'
            temperature: Sampling temperature (0.0 to 1.0)
            max_tokens: Maximum tokens to generate
            response_format: 'json' for JSON mode, 'text' for plain text

        Returns:
            Dict with:
            - 'content': Generated text content
            - 'tokens_input': Number of prompt tokens used
            - 'tokens_output': Number of completion tokens generated

        Raises:
            RateLimitExceededError: If rate limit exceeded after max retries
            ProviderError: If provider returns non-retryable error
        """
        # Acquire rate limit token before making request
        await self.rate_limiter.acquire()

        # Create Langfuse trace if client is available
        trace = None
        generation = None
        if self.langfuse:
            trace = self.langfuse.trace(
                name=f"llm-{self.provider_name}",
                metadata={
                    "provider": self.provider_name,
                    "model": self.model_name,
                    "base_url": self.base_url,
                },
            )
            generation = trace.generation(
                name="chat_completion",
                model=self.model_name,
                input=messages,
            )

        try:
            result = await self._request_with_backoff(
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                response_format=response_format,
            )

            # End Langfuse generation with success
            if generation:
                generation.end(
                    output=result["content"],
                    usage={
                        "input": result["tokens_input"],
                        "output": result["tokens_output"],
                    },
                )

            return result

        except RateLimitExceededError:
            # Log error to Langfuse
            if generation:
                generation.end(
                    status_message="Rate limit exceeded after max retries",
                    level="ERROR",
                )
            raise

        except Exception as e:
            # Log error to Langfuse
            if generation:
                generation.end(
                    status_message=str(e),
                    level="ERROR",
                )
            # Wrap non-rate-limit errors as ProviderError
            if not isinstance(e, RateLimitExceededError):
                raise ProviderError(str(e)) from e
            raise

    async def _request_with_backoff(
        self,
        messages: list[dict[str, str]],
        temperature: float,
        max_tokens: int,
        response_format: str,
    ) -> dict[str, Any]:
        """
        Make request with exponential backoff on rate limit errors.

        Implements exponential backoff with jitter when receiving 429
        rate limit errors from the provider.

        Args:
            messages: List of message dicts
            temperature: Sampling temperature
            max_tokens: Maximum tokens
            response_format: Response format ('json' or 'text')

        Returns:
            Result dict from _make_request

        Raises:
            RateLimitExceededError: If max retries exceeded
            Exception: If non-rate-limit error occurs
        """
        last_error: Exception | None = None

        for attempt in range(self.max_retries):
            try:
                return await self._make_request(
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    response_format=response_format,
                )
            except OpenAIRateLimitError as e:
                last_error = e

                if attempt == self.max_retries - 1:
                    logger.warning(
                        "rate_limit_max_retries_exceeded",
                        provider=self.provider_name,
                        model=self.model_name,
                        attempts=self.max_retries,
                    )
                    raise RateLimitExceededError(
                        f"Rate limit exceeded after {self.max_retries} retries"
                    ) from e

                # Exponential backoff with jitter
                wait_time = (self.backoff_base**attempt) + random.uniform(0, 1)
                logger.info(
                    "rate_limited_backing_off",
                    provider=self.provider_name,
                    attempt=attempt + 1,
                    max_retries=self.max_retries,
                    wait_seconds=round(wait_time, 2),
                )
                await asyncio.sleep(wait_time)

        # Should not reach here, but just in case
        raise RateLimitExceededError(
            "Unexpected: exited retry loop without success"
        ) from last_error

    async def _make_request(
        self,
        messages: list[dict[str, str]],
        temperature: float,
        max_tokens: int,
        response_format: str,
    ) -> dict[str, Any]:
        """
        Make single API request to the provider.

        Args:
            messages: List of message dicts
            temperature: Sampling temperature
            max_tokens: Maximum tokens
            response_format: Response format ('json' or 'text')

        Returns:
            Dict with 'content', 'tokens_input', 'tokens_output'

        Raises:
            OpenAIRateLimitError: If provider returns 429
            Exception: If provider returns other error
        """
        kwargs: dict[str, Any] = {
            "model": self.model_name,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }

        # Add JSON mode if requested
        if response_format == "json":
            kwargs["response_format"] = {"type": "json_object"}

        start_time = time.monotonic()
        response = await self.client.chat.completions.create(**kwargs)
        latency_ms = int((time.monotonic() - start_time) * 1000)

        logger.debug(
            "llm_request_completed",
            provider=self.provider_name,
            model=self.model_name,
            latency_ms=latency_ms,
            tokens_input=response.usage.prompt_tokens,
            tokens_output=response.usage.completion_tokens,
        )

        return {
            "content": response.choices[0].message.content,
            "tokens_input": response.usage.prompt_tokens,
            "tokens_output": response.usage.completion_tokens,
        }

    async def health_check(self) -> dict[str, Any]:
        """
        Check provider health with a minimal request.

        Makes a minimal chat completion request (1 token max) to verify
        the provider is accessible and responding.

        Returns:
            Dict with:
            - 'healthy': bool - True if provider is healthy
            - 'latency_ms': int - Response latency in milliseconds (if healthy)
            - 'provider': str - Provider name
            - 'error': str - Error message (if unhealthy)
        """
        try:
            start_time = time.monotonic()
            await self.client.chat.completions.create(
                model=self.model_name,
                messages=[{"role": "user", "content": "ping"}],
                max_tokens=1,
            )
            latency_ms = int((time.monotonic() - start_time) * 1000)

            logger.info(
                "health_check_success",
                provider=self.provider_name,
                latency_ms=latency_ms,
            )

            return {
                "healthy": True,
                "latency_ms": latency_ms,
                "provider": self.provider_name,
            }

        except Exception as e:
            logger.warning(
                "health_check_failed",
                provider=self.provider_name,
                error=str(e),
            )

            return {
                "healthy": False,
                "latency_ms": None,
                "provider": self.provider_name,
                "error": str(e),
            }
