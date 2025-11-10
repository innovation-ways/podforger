"""
Ollama LLM Client.

Client for local Ollama LLM API.
"""

import httpx
import structlog
from typing import List, Dict, Any

logger = structlog.get_logger(__name__)


class OllamaClient:
    """Client for Ollama LLM API."""

    def __init__(self, model_name: str, api_endpoint: str) -> None:
        self.model_name = model_name
        self.api_endpoint = api_endpoint
        self.client = httpx.AsyncClient(timeout=300.0)  # 5 minutes for large model inference

    async def chat_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.3,
        max_tokens: int = 2500,
        response_format: str = "json",
    ) -> Dict[str, Any]:
        """
        Call Ollama chat completion API.

        Args:
            messages: List of message dicts with 'role' and 'content'
            temperature: Sampling temperature (0.0 to 1.0)
            max_tokens: Maximum tokens to generate
            response_format: 'json' for JSON mode, 'text' for plain text

        Returns:
            Dict with 'content', 'tokens_input', 'tokens_output'
        """
        url = f"{self.api_endpoint}/api/chat"

        payload: Dict[str, Any] = {
            "model": self.model_name,
            "messages": messages,
            "stream": False,
            "options": {"temperature": temperature, "num_predict": max_tokens},
        }

        if response_format == "json":
            payload["format"] = "json"

        response = await self.client.post(url, json=payload)
        response.raise_for_status()

        data = response.json()

        # Extract token usage from Ollama response
        tokens_input = data.get("prompt_eval_count", 0)
        tokens_output = data.get("eval_count", 0)

        return {
            "content": data["message"]["content"],
            "tokens_input": tokens_input,
            "tokens_output": tokens_output,
        }

    async def close(self) -> None:
        """Close the HTTP client."""
        await self.client.aclose()
