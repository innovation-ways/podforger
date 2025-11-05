"""
OpenAI LLM Client.

Client for OpenAI API.
"""

import os
import structlog
from typing import List, Dict, Any
from openai import AsyncOpenAI

logger = structlog.get_logger(__name__)


class OpenAIClient:
    """Client for OpenAI API."""

    def __init__(self, model_name: str, api_key_env_var: str) -> None:
        self.model_name = model_name

        # Get API key from environment
        api_key = os.getenv(api_key_env_var)
        if not api_key:
            raise ValueError(
                f"API key not found in environment variable: {api_key_env_var}"
            )

        self.client = AsyncOpenAI(api_key=api_key)

    async def chat_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.3,
        max_tokens: int = 2500,
        response_format: str = "json",
    ) -> Dict[str, Any]:
        """
        Call OpenAI chat completion API.

        Args:
            messages: List of message dicts with 'role' and 'content'
            temperature: Sampling temperature (0.0 to 1.0)
            max_tokens: Maximum tokens to generate
            response_format: 'json' for JSON mode, 'text' for plain text

        Returns:
            Dict with 'content', 'tokens_input', 'tokens_output'
        """
        kwargs: Dict[str, Any] = {
            "model": self.model_name,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }

        if response_format == "json":
            kwargs["response_format"] = {"type": "json_object"}

        response = await self.client.chat.completions.create(**kwargs)

        return {
            "content": response.choices[0].message.content,
            "tokens_input": response.usage.prompt_tokens,
            "tokens_output": response.usage.completion_tokens,
        }
