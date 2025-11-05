"""
Langfuse Client for LLM Observability

Provides tracing and monitoring for LLM operations and article selection decisions.
"""
from typing import Optional, Dict, Any, List
from contextlib import asynccontextmanager
from langfuse import Langfuse
from app.core.config import settings
import structlog

logger = structlog.get_logger(__name__)


class LangfuseClient:
    """
    Langfuse client wrapper for observability

    Provides context managers for tracing operations and logging decisions.
    """

    def __init__(self):
        self._client: Optional[Langfuse] = None
        self._enabled = bool(
            settings.LANGFUSE_PUBLIC_KEY and
            settings.LANGFUSE_SECRET_KEY
        )

        if self._enabled:
            try:
                self._client = Langfuse(
                    public_key=settings.LANGFUSE_PUBLIC_KEY,
                    secret_key=settings.LANGFUSE_SECRET_KEY,
                    host=settings.LANGFUSE_URL,
                )
                logger.info(
                    "langfuse_initialized",
                    host=settings.LANGFUSE_URL,
                    enabled=True
                )
            except Exception as e:
                logger.warning(
                    "langfuse_initialization_failed",
                    error=str(e),
                    enabled=False
                )
                self._enabled = False
        else:
            logger.info(
                "langfuse_disabled",
                reason="missing_credentials"
            )

    @property
    def enabled(self) -> bool:
        """Check if Langfuse is enabled and initialized"""
        return self._enabled and self._client is not None

    def create_trace(
        self,
        name: str,
        user_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        tags: Optional[List[str]] = None,
    ):
        """
        Create new trace for operation tracking

        Args:
            name: Trace name (e.g., "article_selection")
            user_id: Optional user ID
            metadata: Optional metadata dict
            tags: Optional list of tags

        Returns:
            Trace object if enabled, None otherwise
        """
        if not self.enabled:
            return None

        try:
            return self._client.trace(
                name=name,
                user_id=user_id,
                metadata=metadata or {},
                tags=tags or [],
            )
        except Exception as e:
            logger.error(
                "langfuse_trace_creation_failed",
                name=name,
                error=str(e)
            )
            return None

    def log_article_selection(
        self,
        podcast_id: int,
        selected_count: int,
        candidate_count: int,
        selection_criteria: Dict[str, Any],
        selected_articles: List[Dict[str, Any]],
        trace_id: Optional[str] = None,
    ) -> Optional[str]:
        """
        Log article selection decision with full context

        Args:
            podcast_id: Podcast ID
            selected_count: Number of articles selected
            candidate_count: Number of candidate articles
            selection_criteria: Criteria used (min_confidence, max_age, etc.)
            selected_articles: List of selected article dicts with scores
            trace_id: Optional parent trace ID

        Returns:
            Trace ID if logging succeeded, None otherwise
        """
        if not self.enabled:
            return None

        try:
            trace = self.create_trace(
                name="article_selection",
                metadata={
                    "podcast_id": podcast_id,
                    "selected_count": selected_count,
                    "candidate_count": candidate_count,
                    "selection_criteria": selection_criteria,
                    "selected_articles": selected_articles,
                    "selection_ratio": f"{selected_count}/{candidate_count}",
                },
                tags=["article_selection", f"podcast_{podcast_id}"],
            )

            if trace:
                logger.info(
                    "langfuse_article_selection_logged",
                    trace_id=trace.id,
                    podcast_id=podcast_id,
                    selected_count=selected_count
                )
                return trace.id

        except Exception as e:
            logger.error(
                "langfuse_article_selection_logging_failed",
                podcast_id=podcast_id,
                error=str(e)
            )

        return None

    def log_state_transition(
        self,
        episode_id: int,
        from_state: str,
        to_state: str,
        podcast_id: int,
        success: bool,
        error: Optional[str] = None,
    ) -> Optional[str]:
        """
        Log episode state transition

        Args:
            episode_id: Episode ID
            from_state: Previous state
            to_state: New state
            podcast_id: Podcast ID
            success: Whether transition succeeded
            error: Optional error message if failed

        Returns:
            Trace ID if logging succeeded, None otherwise
        """
        if not self.enabled:
            return None

        try:
            trace = self.create_trace(
                name="episode_state_transition",
                metadata={
                    "episode_id": episode_id,
                    "podcast_id": podcast_id,
                    "from_state": from_state,
                    "to_state": to_state,
                    "success": success,
                    "error": error,
                },
                tags=["state_transition", f"episode_{episode_id}"],
            )

            if trace:
                return trace.id

        except Exception as e:
            logger.error(
                "langfuse_state_transition_logging_failed",
                episode_id=episode_id,
                error=str(e)
            )

        return None

    def flush(self):
        """Flush pending traces (call before shutdown)"""
        if self.enabled and self._client:
            try:
                self._client.flush()
                logger.info("langfuse_flushed")
            except Exception as e:
                logger.error("langfuse_flush_failed", error=str(e))


# Global Langfuse client instance
langfuse_client = LangfuseClient()
