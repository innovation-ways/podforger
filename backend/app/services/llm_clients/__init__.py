"""LLM client implementations for multi-provider support.

Exports:
    OllamaClient: Client for local Ollama LLM API
    OpenAIClient: Client for OpenAI API
    AnthropicClient: Client for Anthropic Claude API
    OpenAICompatibleClient: Generic client for OpenAI-compatible APIs (Cerebras, Groq, etc.)
    RateLimiter: Token bucket rate limiter for API requests
    RateLimitExceededError: Raised when rate limit exceeded after max retries
    ProviderError: Raised when provider returns non-retryable error
    get_rate_limiter: Get shared rate limiter from global registry (F112)
    reset_all_limiters: Reset all rate limiters (for testing)
    get_limiter_stats: Get stats for all registered limiters
"""

from app.services.llm_clients.anthropic_client import AnthropicClient
from app.services.llm_clients.ollama_client import OllamaClient
from app.services.llm_clients.openai_client import OpenAIClient
from app.services.llm_clients.openai_compatible_client import (
    OpenAICompatibleClient,
    ProviderError,
    RateLimitExceededError,
)
from app.services.llm_clients.rate_limiter import RateLimiter
from app.services.llm_clients.rate_limiter_registry import (
    get_limiter_stats,
    get_rate_limiter,
    reset_all_limiters,
)

__all__ = [
    "OllamaClient",
    "OpenAIClient",
    "AnthropicClient",
    "OpenAICompatibleClient",
    "RateLimiter",
    "RateLimitExceededError",
    "ProviderError",
    "get_rate_limiter",
    "reset_all_limiters",
    "get_limiter_stats",
]
