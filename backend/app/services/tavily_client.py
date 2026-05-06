"""
Tavily Search API Client (F086).

Provides web search capabilities for topic research via Tavily API.
Includes error handling, rate limiting, and Langfuse observability.
"""

from dataclasses import dataclass

import httpx
from structlog import get_logger

from app.core.config import settings
from app.core.langfuse_client import langfuse_client

logger = get_logger(__name__)

TAVILY_API_URL = "https://api.tavily.com/search"


@dataclass
class TavilySearchResult:
    """Single search result from Tavily API."""

    title: str
    url: str
    content: str  # Snippet from Tavily
    score: float  # Relevance score (0-1)
    position: int  # Rank in results


class TavilyAPIError(Exception):
    """Tavily API error."""

    pass


class TavilyRateLimitError(TavilyAPIError):
    """Tavily rate limit exceeded."""

    pass


class TavilyClient:
    """
    Client for Tavily Search API.

    Handles authentication, request/response, error handling,
    and observability via Langfuse.

    Usage:
        client = TavilyClient()  # Uses settings.TAVILY_API_KEY
        results = await client.search("AI regulation EU 2025")
        for result in results:
            print(f"{result.title}: {result.url}")
    """

    def __init__(self, api_key: str | None = None):
        """
        Initialize Tavily client.

        Args:
            api_key: Tavily API key (defaults to settings.TAVILY_API_KEY)

        Raises:
            ValueError: If API key is not provided and not in settings
        """
        self.api_key = api_key or settings.TAVILY_API_KEY
        if not self.api_key:
            raise ValueError("TAVILY_API_KEY not configured")

    async def search(
        self,
        query: str,
        max_results: int = 5,
        search_depth: str = "advanced",
    ) -> list[TavilySearchResult]:
        """
        Execute Tavily search.

        Args:
            query: Search query string
            max_results: Maximum results to return (1-10)
            search_depth: 'basic' or 'advanced' (advanced provides more context)

        Returns:
            List of TavilySearchResult objects

        Raises:
            TavilyAPIError: If API call fails
            TavilyRateLimitError: If rate limited
        """
        # Log to Langfuse for observability
        langfuse_client.create_trace(
            name="tavily_search",
            metadata={"query": query, "max_results": max_results},
            tags=["tavily", "search"],
        )

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    TAVILY_API_URL,
                    json={
                        "api_key": self.api_key,
                        "query": query,
                        "search_depth": search_depth,
                        "max_results": max_results,
                        "include_answer": False,
                        "include_raw_content": False,
                    },
                )

                if response.status_code == 429:
                    logger.warning("tavily_rate_limited", query=query)
                    raise TavilyRateLimitError("Tavily rate limit exceeded")

                if response.status_code != 200:
                    logger.error(
                        "tavily_api_error",
                        query=query,
                        status_code=response.status_code,
                        response=response.text,
                    )
                    raise TavilyAPIError(
                        f"Tavily API error: {response.status_code} - {response.text}"
                    )

                data = response.json()

                results = [
                    TavilySearchResult(
                        title=r.get("title", ""),
                        url=r.get("url", ""),
                        content=r.get("content", ""),
                        score=r.get("score", 0.0),
                        position=idx + 1,
                    )
                    for idx, r in enumerate(data.get("results", []))
                ]

                logger.info(
                    "tavily_search_complete",
                    query=query,
                    results_count=len(results),
                )

                return results

        except httpx.TimeoutException as e:
            logger.error("tavily_search_timeout", query=query)
            raise TavilyAPIError("Tavily search timed out") from e

        except TavilyAPIError:
            # Re-raise our custom errors
            raise

        except Exception as e:
            logger.error("tavily_search_failed", query=query, error=str(e))
            raise TavilyAPIError(f"Tavily search failed: {str(e)}") from e
