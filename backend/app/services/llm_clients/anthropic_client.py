"""
Anthropic LLM Client.

Client for Anthropic Claude API.
"""

import os
import structlog
from typing import List, Dict, Any
from anthropic import AsyncAnthropic

logger = structlog.get_logger(__name__)


class AnthropicClient:
    """Client for Anthropic Claude API."""

    def __init__(self, model_name: str, api_key_env_var: str) -> None:
        self.model_name = model_name

        # Get API key from environment
        api_key = os.getenv(api_key_env_var)
        if not api_key:
            raise ValueError(
                f"API key not found in environment variable: {api_key_env_var}"
            )

        self.client = AsyncAnthropic(api_key=api_key)

    async def chat_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.3,
        max_tokens: int = 2500,
        response_format: str = "json",
    ) -> Dict[str, Any]:
        """
        Call Anthropic chat completion API.

        Args:
            messages: List of message dicts with 'role' and 'content'
            temperature: Sampling temperature (0.0 to 1.0)
            max_tokens: Maximum tokens to generate
            response_format: 'json' for JSON mode, 'text' for plain text (ignored for Anthropic)

        Returns:
            Dict with 'content', 'tokens_input', 'tokens_output'
        """
        # Anthropic uses system parameter separately
        system_message = None
        user_messages = []

        for msg in messages:
            if msg["role"] == "system":
                system_message = msg["content"]
            else:
                user_messages.append(msg)

        kwargs: Dict[str, Any] = {
            "model": self.model_name,
            "messages": user_messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }

        if system_message:
            kwargs["system"] = system_message

        response = await self.client.messages.create(**kwargs)

        return {
            "content": response.content[0].text,
            "tokens_input": response.usage.input_tokens,
            "tokens_output": response.usage.output_tokens,
        }
