"""
Ollama LLM Client.

Client for local Ollama LLM API.
"""

from typing import Any

import httpx
import structlog

logger = structlog.get_logger(__name__)


class OllamaClient:
    """Client for Ollama LLM API."""

    def __init__(self, model_name: str, api_endpoint: str) -> None:
        self.model_name = model_name
        self.api_endpoint = api_endpoint
        self.client = httpx.AsyncClient(timeout=300.0)  # 5 minutes for large model inference

    async def chat_completion(
        self,
        messages: list[dict[str, str]],
        temperature: float = 0.3,
        max_tokens: int = 2500,
        response_format: str | dict = "json",
    ) -> dict[str, Any]:
        """
        Call Ollama chat completion API.

        Args:
            messages: List of message dicts with 'role' and 'content'
            temperature: Sampling temperature (0.0 to 1.0)
            max_tokens: Maximum tokens to generate
            response_format: 'json' for generic JSON mode, 'text' for plain text,
                or a JSON schema dict for structured output enforcement

        Returns:
            Dict with 'content', 'tokens_input', 'tokens_output'
        """
        url = f"{self.api_endpoint}/api/chat"

        payload: dict[str, Any] = {
            "model": self.model_name,
            "messages": messages,
            "stream": False,
            "options": {"temperature": temperature, "num_predict": max_tokens},
        }

        if isinstance(response_format, dict):
            # JSON schema enforcement — Ollama validates output against the schema
            payload["format"] = response_format
        elif response_format == "json":
            payload["format"] = "json"

        try:
            response = await self.client.post(url, json=payload)
            response.raise_for_status()
        except httpx.ConnectError as e:
            logger.error(
                "ollama_connection_failed",
                url=url,
                model=self.model_name,
                error=str(e),
            )
            raise RuntimeError(
                f"Cannot connect to Ollama at {self.api_endpoint}. "
                f"Ensure Ollama is running and accessible. Error: {e}"
            ) from e
        except httpx.HTTPStatusError as e:
            logger.error(
                "ollama_http_error",
                url=url,
                model=self.model_name,
                status_code=e.response.status_code,
                error=str(e),
            )
            raise

        data = response.json()

        # Extract token usage from Ollama response
        tokens_input = data.get("prompt_eval_count", 0)
        tokens_output = data.get("eval_count", 0)

        # Validate response has content
        message = data.get("message", {})
        content = message.get("content", "")

        if not content or not content.strip():
            logger.error(
                "ollama_empty_response",
                model=self.model_name,
                url=url,
                response_data=data,
            )
            raise RuntimeError(
                f"Ollama returned empty response for model {self.model_name}. "
                f"The model may not be loaded or may have failed to generate content. "
                f"Response data: {data}"
            )

        return {
            "content": content,
            "tokens_input": tokens_input,
            "tokens_output": tokens_output,
        }

    async def close(self) -> None:
        """Close the HTTP client."""
        await self.client.aclose()
