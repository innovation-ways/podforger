"""
Article Classification Service.

LLM-based article classification with Langfuse tracking and cost calculation.
"""

import json
import structlog
from typing import Dict, Any, Optional
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession
from langfuse import Langfuse

from app.models.rss import RSSArticle
from app.models.podcast import Podcast
from app.models.llm import LLMConfiguration
from app.models.classification import RSSArticleClassification
from app.services.prompt_injection_validator import PromptInjectionValidator
from app.services.llm_clients.ollama_client import OllamaClient
from app.services.llm_clients.openai_client import OpenAIClient
from app.services.llm_clients.anthropic_client import AnthropicClient

logger = structlog.get_logger(__name__)


class ArticleClassificationService:
    """Service for LLM-based article classification."""

    def __init__(
        self,
        session: AsyncSession,
        llm_client: Optional[Any] = None,
        langfuse_client: Optional[Langfuse] = None,
    ) -> None:
        self.session = session
        self.llm_client = llm_client
        # Make Langfuse optional - only initialize if configured
        try:
            self.langfuse = langfuse_client or Langfuse()
        except ValueError:
            logger.warning(
                "langfuse_not_configured", message="Langfuse not configured, tracking disabled"
            )
            self.langfuse = None
        self.validator = PromptInjectionValidator()

    async def classify_article(
        self,
        article_id: int,
        podcast_id: int,
        llm_config_id: int,
        job_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Classify single article for podcast relevance.

        Args:
            article_id: Article ID to classify
            podcast_id: Podcast ID to classify for
            llm_config_id: LLM configuration to use
            job_id: Optional classification job ID

        Returns:
            Dict with classification results
        """
        # Get article, podcast, and LLM config
        article = await self.session.get(RSSArticle, article_id)
        podcast = await self.session.get(Podcast, podcast_id)
        llm_config = await self.session.get(LLMConfiguration, llm_config_id)

        if not article or not podcast or not llm_config:
            return {"status": "failed", "error": "Resource not found"}

        # Check if already classified
        existing = await self.session.scalar(
            select(RSSArticleClassification).where(
                and_(
                    RSSArticleClassification.article_id == article_id,
                    RSSArticleClassification.podcast_id == podcast_id,
                )
            )
        )
        if existing:
            logger.info("article_already_classified", article_id=article_id, podcast_id=podcast_id)
            return {"status": "skipped", "reason": "already_classified"}

        # Security: Validate for prompt injection
        is_safe = await self.validator.validate_article_content(
            article.title or "", article.content or article.summary or ""
        )
        if not is_safe:
            logger.warning("prompt_injection_blocked", article_id=article_id)
            return {"status": "failed", "error": "Prompt injection detected"}

        # Create Langfuse trace if available
        if self.langfuse:
            trace = self.langfuse.trace(
                name="article_classification",
                metadata={
                    "article_id": article_id,
                    "podcast_id": podcast_id,
                    "llm_config_id": llm_config_id,
                    "provider": llm_config.provider_name,
                    "model": llm_config.model_name,
                },
            )
        else:
            trace = None

        try:
            # Prepare classification prompt
            prompt = self._build_classification_prompt(article, podcast)

            # Get LLM client
            if not self.llm_client:
                self.llm_client = self._create_llm_client(llm_config)

            # Call LLM with Langfuse generation tracking if available
            if trace:
                generation = trace.generation(
                    name="classification_llm_call", model=llm_config.model_name, input=prompt
                )
            else:
                generation = None

            response = await self.llm_client.chat_completion(
                messages=[{"role": "user", "content": prompt}],
                temperature=llm_config.temperature or 0.3,
                max_tokens=llm_config.max_tokens or 2500,
                response_format="json",
            )

            # Parse JSON response
            result = json.loads(response["content"])

            # Calculate cost
            tokens_input = response.get("tokens_input", 0)
            tokens_output = response.get("tokens_output", 0)
            cost_eur = (tokens_input / 1000 * llm_config.cost_per_1k_input_tokens) + (
                tokens_output / 1000 * llm_config.cost_per_1k_output_tokens
            )

            # Update Langfuse generation if available
            if generation:
                generation.end(
                    output=result,
                    usage={
                        "input": tokens_input,
                        "output": tokens_output,
                        "total": tokens_input + tokens_output,
                    },
                    metadata={"cost_eur": cost_eur},
                )

            # Store classification
            classification = RSSArticleClassification(
                article_id=article_id,
                podcast_id=podcast_id,
                status="completed",
                llm_config_id=llm_config_id,
                is_relevant=result["is_relevant"],
                confidence_score=result["confidence_score"],
                reasoning_snippet=result.get("reasoning"),
                llm_model=llm_config.model_name,
                llm_provider=llm_config.provider_name,
                tokens_used=tokens_input + tokens_output,
            )

            self.session.add(classification)
            await self.session.commit()

            # Finalize Langfuse trace if available
            if trace:
                trace.score(name="confidence", value=result["confidence_score"] / 100)

            logger.info(
                "article_classified",
                article_id=article_id,
                podcast_id=podcast_id,
                is_relevant=result["is_relevant"],
                confidence=result["confidence_score"],
                cost_eur=cost_eur,
            )

            return {
                "status": "completed",
                "is_relevant": result["is_relevant"],
                "confidence_score": result["confidence_score"],
                "reasoning": result.get("reasoning"),
                "tokens_used": tokens_input + tokens_output,
                "cost_eur": cost_eur,
            }

        except Exception as e:
            logger.exception("classification_error", article_id=article_id, error=str(e))

            # Store failed classification
            classification = RSSArticleClassification(
                article_id=article_id,
                podcast_id=podcast_id,
                status="failed",
                llm_config_id=llm_config_id,
                is_relevant=False,
                confidence_score=0,
                llm_model=llm_config.model_name if llm_config else None,
                llm_provider=llm_config.provider_name if llm_config else None,
            )
            self.session.add(classification)
            await self.session.commit()

            if trace:
                trace.update(level="ERROR", status_message=str(e))

            return {"status": "failed", "error": str(e)}

    def _build_classification_prompt(self, article: RSSArticle, podcast: Podcast) -> str:
        """Build classification prompt with article and podcast context."""
        content = self.validator.sanitize_content(
            article.content or article.summary or "", max_length=8000
        )

        prompt = f"""You are an article classification system for a podcast generation platform.

**Podcast Information**:
- Name: {podcast.title}
- Description: {podcast.description or "N/A"}
- Topics of Interest: {podcast.topic_focus or "N/A"}

**Article to Classify**:
- Title: {article.title}
- Published: {article.published_date}
- Content: {content}

**Task**: Determine if this article is relevant to the podcast's topics and would be valuable content for an episode.

**Output Format** (JSON):
{{
    "is_relevant": true/false,
    "confidence_score": 0-100,
    "reasoning": "Brief explanation of decision",
    "extracted_topics": ["topic1", "topic2", ...],
    "sentiment_score": 0-100
}}

**Guidelines**:
- is_relevant: true if article aligns with podcast topics, false otherwise
- confidence_score: 0-100, how confident you are in the decision
- reasoning: 1-2 sentence explanation
- extracted_topics: Key topics/themes from article (max 5)
- sentiment_score: 0=very negative, 50=neutral, 100=very positive

Respond ONLY with valid JSON. No additional text."""

        return prompt

    def _create_llm_client(self, config: LLMConfiguration) -> Any:
        """Create LLM client based on provider."""
        if config.provider_name == "ollama":
            return OllamaClient(
                model_name=config.model_name,
                api_endpoint="http://iw-dev-01:11434",
            )
        elif config.provider_name == "openai":
            return OpenAIClient(
                model_name=config.model_name,
                api_key_env_var="OPENAI_API_KEY",
            )
        elif config.provider_name == "anthropic":
            return AnthropicClient(
                model_name=config.model_name,
                api_key_env_var="ANTHROPIC_API_KEY",
            )
        else:
            raise ValueError(f"Unsupported provider: {config.provider_name}")
