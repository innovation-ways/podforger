"""
LLM Client Factory.

Factory for creating LLM clients based on configuration.
Supports Ollama, OpenAI, Anthropic, and OpenAI-compatible providers.
"""

from typing import Any

import structlog

from app.core.langfuse_client import langfuse_client
from app.models.llm import LLMConfiguration, LLMProvider
from app.services.llm_clients.anthropic_client import AnthropicClient
from app.services.llm_clients.ollama_client import OllamaClient
from app.services.llm_clients.openai_client import OpenAIClient
from app.services.llm_clients.openai_compatible_client import OpenAICompatibleClient

logger = structlog.get_logger(__name__)


def create_llm_client(config: LLMConfiguration) -> Any:
    """
    Create LLM client based on configuration.

    Factory function that creates the appropriate LLM client based on
    the provider specified in the configuration.

    Args:
        config: LLM configuration from database

    Returns:
        LLM client instance (OllamaClient, OpenAIClient, AnthropicClient,
        or OpenAICompatibleClient)

    Raises:
        ValueError: If provider is not supported

    Example:
        config = await llm_config_selector.select_config("classification")
        client = create_llm_client(config)
        result = await client.chat_completion(messages=[...])
    """
    provider = config.provider_name

    logger.debug(
        "creating_llm_client",
        provider=provider,
        model=config.model_name,
        usage_context=config.usage_context,
    )

    if provider == LLMProvider.OLLAMA.value or provider == "ollama":
        return OllamaClient(
            model_name=config.model_name,
            api_endpoint=config.api_endpoint or "http://localhost:11434",
        )

    elif provider == LLMProvider.OPENAI.value or provider == "openai":
        if not config.api_key_env_var:
            raise ValueError(
                f"api_key_env_var is required for OpenAI provider "
                f"(config: {config.config_name})"
            )
        return OpenAIClient(
            model_name=config.model_name,
            api_key_env_var=config.api_key_env_var,
        )

    elif provider == LLMProvider.ANTHROPIC.value or provider == "anthropic":
        if not config.api_key_env_var:
            raise ValueError(
                f"api_key_env_var is required for Anthropic provider "
                f"(config: {config.config_name})"
            )
        return AnthropicClient(
            model_name=config.model_name,
            api_key_env_var=config.api_key_env_var,
        )

    elif provider == LLMProvider.OPENAI_COMPATIBLE.value or provider == "openai_compatible":
        # Get additional parameters from model_config JSON
        additional_params = config.additional_parameters or {}

        if not config.api_key_env_var:
            raise ValueError(
                f"api_key_env_var is required for OpenAI-compatible provider "
                f"(config: {config.config_name})"
            )

        base_url = additional_params.get("base_url")
        if not base_url:
            raise ValueError(
                f"base_url is required in additional_parameters for OpenAI-compatible provider "
                f"(config: {config.config_name})"
            )

        # Get optional parameters with defaults
        rate_limit_rpm = additional_params.get("rate_limit_rpm", 25)
        provider_name = additional_params.get("provider_name", "unknown")
        max_retries = additional_params.get("max_retries", 3)
        backoff_base = additional_params.get("backoff_base", 2.0)

        # Get Langfuse client if available
        lf_client = langfuse_client._client if langfuse_client.enabled else None

        return OpenAICompatibleClient(
            model_name=config.model_name,
            api_key_env_var=config.api_key_env_var,
            base_url=base_url,
            rate_limit_rpm=rate_limit_rpm,
            provider_name=provider_name,
            langfuse_client=lf_client,
            max_retries=max_retries,
            backoff_base=backoff_base,
        )

    else:
        raise ValueError(f"Unsupported LLM provider: {provider}")
