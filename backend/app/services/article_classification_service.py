"""
Article Classification Service.

LLM-based article classification with Langfuse tracking and cost calculation.
"""

import json
from typing import Any

import structlog
from langfuse import Langfuse
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.classification import RSSArticleClassification
from app.models.llm import LLMConfiguration
from app.models.podcast import Podcast
from app.models.rss import RSSArticle
from app.services.llm_clients.anthropic_client import AnthropicClient
from app.services.llm_clients.ollama_client import OllamaClient
from app.services.llm_clients.openai_client import OpenAIClient
from app.services.prompt_injection_validator import PromptInjectionValidator
from app.services.prompt_template_service import PromptTemplateService

logger = structlog.get_logger(__name__)


class ArticleClassificationService:
    """Service for LLM-based article classification."""

    def __init__(
        self,
        session: AsyncSession,
        llm_client: Any | None = None,
        langfuse_client: Langfuse | None = None,
    ) -> None:
        self.session = session
        self.llm_client = llm_client

        # Initialize Langfuse with explicit settings if not provided
        self.langfuse: Langfuse | None = None
        if langfuse_client:
            # Use provided client (for testing)
            self.langfuse = langfuse_client
        elif settings.LANGFUSE_PUBLIC_KEY and settings.LANGFUSE_SECRET_KEY:
            # Initialize with settings
            try:
                self.langfuse = Langfuse(
                    public_key=settings.LANGFUSE_PUBLIC_KEY,
                    secret_key=settings.LANGFUSE_SECRET_KEY,
                    host=settings.LANGFUSE_URL,
                )
                logger.info("langfuse_initialized_for_classification")
            except Exception as e:
                logger.warning("langfuse_initialization_failed", error=str(e))
                self.langfuse = None
        else:
            logger.info("langfuse_disabled_for_classification", reason="missing_credentials")

        self.validator = PromptInjectionValidator()
        # DD-18: Initialize PromptTemplateService for database-driven prompts
        self.prompt_service = PromptTemplateService(session)

    async def classify_article(
        self,
        article_id: int,
        podcast_id: int,
        llm_config_id: int,
        job_id: int | None = None,
    ) -> dict[str, Any]:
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
            prompt = await self._build_classification_prompt(article, podcast)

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
                tokens_input=tokens_input,
                tokens_output=tokens_output,
                cost_eur=cost_eur,
                langfuse_trace_id=trace.id if trace else None,
                extracted_topics=result.get("extracted_topics", []),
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
                "extracted_topics": result.get("extracted_topics", []),
                "tokens_used": tokens_input + tokens_output,
                "cost_eur": cost_eur,
            }

        except Exception as e:
            logger.exception("classification_error", article_id=article_id, error=str(e))

            # Rollback any failed transaction state before attempting new operations
            try:
                await self.session.rollback()
            except Exception:
                pass  # Ignore rollback errors

            # Store failed classification
            try:
                classification = RSSArticleClassification(
                    article_id=article_id,
                    podcast_id=podcast_id,
                    status="error",
                    llm_config_id=llm_config_id,
                    is_relevant=False,
                    confidence_score=0,
                    llm_model=llm_config.model_name if llm_config else None,
                    llm_provider=llm_config.provider_name if llm_config else None,
                )
                self.session.add(classification)
                await self.session.commit()
            except Exception as store_error:
                logger.warning(
                    "failed_to_store_error_classification",
                    article_id=article_id,
                    error=str(store_error),
                )
                try:
                    await self.session.rollback()
                except Exception:
                    pass

            if trace:
                trace.update(level="ERROR", status_message=str(e))

            return {"status": "failed", "error": str(e)}

    async def _build_classification_prompt(
        self, article: RSSArticle, podcast: Podcast
    ) -> str:
        """
        Build classification prompt using database template.

        DD-18: Load prompt from prompt_templates table via PromptTemplateService.
        """
        content = self.validator.sanitize_content(
            article.content or article.summary or "", max_length=8000
        )

        # DD-18: Load prompt from database using PromptTemplateService
        # F095: Include podcast LLM instructions for AI guidance
        prompt = await self.prompt_service.get_prompt(
            template_name="article_classification",
            variables={
                "podcast_title": podcast.title,
                "podcast_description": podcast.description or "N/A",
                "podcast_topics": podcast.topic_focus or "N/A",
                "podcast_llm_instructions": podcast.description_llm or "N/A",  # F095
                "article_title": article.title,
                "article_published": str(article.published_date),
                "article_content": content,
            },
        )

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
