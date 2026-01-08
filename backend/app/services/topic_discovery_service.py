"""
Topic Discovery Service

LLM-based topic discovery, clustering, and selection from classified articles.
"""

from typing import Any

import structlog
from langfuse import Langfuse
from sqlalchemy import case, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.classification import RSSArticleClassification
from app.models.llm import LLMConfiguration
from app.models.podcast import Podcast
from app.models.rss import RSSArticle
from app.models.topic import Topic
from app.services.llm_clients.anthropic_client import AnthropicClient
from app.services.llm_clients.ollama_client import OllamaClient
from app.services.llm_clients.openai_client import OpenAIClient
from app.services.llm_config_selector import LLMConfigSelector
from app.services.prompt_template_service import PromptTemplateService

logger = structlog.get_logger(__name__)


class TopicDiscoveryService:
    """Service for discovering and managing podcast topics."""

    def __init__(self, db_session: AsyncSession):
        self.db = db_session
        self.llm_selector = LLMConfigSelector(db_session)
        # DD-18: Initialize PromptTemplateService for database-driven prompts
        self.prompt_service = PromptTemplateService(db_session)

        # Initialize Langfuse for LLM observability (same pattern as script_generation)
        self.langfuse: Langfuse | None = None
        if settings.LANGFUSE_PUBLIC_KEY and settings.LANGFUSE_SECRET_KEY:
            try:
                self.langfuse = Langfuse(
                    public_key=settings.LANGFUSE_PUBLIC_KEY,
                    secret_key=settings.LANGFUSE_SECRET_KEY,
                    host=settings.LANGFUSE_URL,
                )
                logger.info("langfuse_initialized_for_topic_discovery")
            except Exception as e:
                logger.warning("langfuse_initialization_failed", error=str(e))
                self.langfuse = None

    async def discover_topics(
        self,
        podcast_id: int,
        articles: list[tuple[RSSArticle, RSSArticleClassification]],
        target_count: int = 3,
    ) -> list[Topic]:
        """
        Discover topics from classified articles using LLM.

        Args:
            podcast_id: Podcast ID
            articles: List of (article, classification) tuples
            target_count: Number of topics to discover

        Returns:
            List of discovered Topic objects
        """
        # Create Langfuse trace for the entire discovery operation
        trace = None
        if self.langfuse:
            try:
                trace = self.langfuse.trace(
                    name="topic_discovery",
                    metadata={
                        "podcast_id": podcast_id,
                        "article_count": len(articles),
                        "target_count": target_count,
                    },
                    tags=["topic_discovery", f"podcast_{podcast_id}"],
                )
            except Exception as e:
                logger.warning("langfuse_trace_creation_failed", error=str(e))
                trace = None

        if not articles:
            logger.info("No articles provided for topic discovery", podcast_id=podcast_id)
            return []

        logger.info(
            "Starting topic discovery",
            podcast_id=podcast_id,
            article_count=len(articles),
            target_count=target_count,
        )

        # Cluster articles by similarity
        clusters = await self.cluster_topics(articles)

        # Generate topics from clusters
        topics = []
        for _i, cluster in enumerate(clusters[:target_count]):
            topic_data = await self._call_llm_for_topics(cluster, podcast_id, trace=trace)

            # Check for duplicates
            is_dup = await self.is_duplicate_topic(
                podcast_id=podcast_id,
                title=topic_data["title"],
                similarity_threshold=0.8,
            )

            if not is_dup:
                topic = Topic(
                    podcast_id=podcast_id,
                    topic_title=topic_data["title"],
                    topic_description=topic_data["description"],
                    relevance_score=75,  # Default relevance score for LLM-generated topics
                    source_article_count=len(cluster["articles"]),
                    topic_source="llm",
                    status="active",
                    is_used=False,
                )
                self.db.add(topic)
                topics.append(topic)

        await self.db.commit()

        for topic in topics:
            await self.db.refresh(topic)

        # F086: Research each topic via Tavily web search
        # Research is enhancement, not requirement - failures don't block episode
        from app.services.topic_research_service import TopicResearchService

        research_service = TopicResearchService(self.db)

        for topic in topics:
            try:
                await research_service.research_topic(topic.topic_id)
            except Exception as e:
                # Log but don't fail - research is enhancement, not requirement
                logger.warning(
                    "topic_research_failed",
                    topic_id=topic.topic_id,
                    error=str(e),
                )

        logger.info(
            "Topic discovery completed",
            podcast_id=podcast_id,
            topics_discovered=len(topics),
        )

        return topics

    async def is_duplicate_topic(
        self,
        podcast_id: int,
        title: str,
        similarity_threshold: float = 0.8,
    ) -> bool:
        """
        Check if topic title is duplicate using simple similarity.

        Args:
            podcast_id: Podcast ID to scope the duplicate check
            title: Topic title to check
            similarity_threshold: Similarity threshold (0.0-1.0)

        Returns:
            True if duplicate found, False otherwise
        """
        # Get existing topics for this podcast only
        result = await self.db.execute(
            select(Topic)
            .where(Topic.podcast_id == podcast_id)
            .where(Topic.status == "active")
            .order_by(Topic.created_date.desc())
            .limit(100)  # Check against recent topics only
        )
        existing_topics = result.scalars().all()

        # Normalize and tokenize titles
        import re

        def normalize_text(text: str) -> list[str]:
            """Normalize text: lowercase, remove punctuation, split into words."""
            text = text.lower()
            text = re.sub(r"[^\w\s]", " ", text)
            words = text.split()
            # Remove common stop words
            stop_words = {"in", "the", "a", "an", "and", "or", "but", "of", "to", "for"}
            return [word for word in words if word not in stop_words and len(word) > 1]

        def word_matches(word1: str, word2: str) -> bool:
            """Check if two words match (exact or stem match)."""
            if word1 == word2:
                return True
            # Simple stemming: remove common suffixes
            for suffix in ["s", "es", "ing", "ed"]:
                if word1.endswith(suffix) and word1[: -len(suffix)] == word2:
                    return True
                if word2.endswith(suffix) and word2[: -len(suffix)] == word1:
                    return True
            return False

        title_words = normalize_text(title)

        for existing in existing_topics:
            existing_words = normalize_text(existing.topic_title)

            # Calculate similarity with fuzzy matching (bidirectional)
            # Count how many words from title match words in existing
            title_matches = sum(
                1 for tw in title_words if any(word_matches(tw, ew) for ew in existing_words)
            )
            # Count how many words from existing match words in title
            existing_matches = sum(
                1 for ew in existing_words if any(word_matches(ew, tw) for tw in title_words)
            )

            # Calculate coverage for both directions
            if len(title_words) > 0 and len(existing_words) > 0:
                title_coverage = title_matches / len(title_words)
                existing_coverage = existing_matches / len(existing_words)

                # If either direction has high coverage (>=0.75), boost the similarity
                # This handles cases where titles are subsets of each other
                if max(title_coverage, existing_coverage) >= 0.75:
                    # Boost: average + 10% bonus
                    combined_similarity = min(1.0, (title_coverage + existing_coverage) / 2 + 0.1)
                else:
                    combined_similarity = (title_coverage + existing_coverage) / 2
            else:
                combined_similarity = 0.0

            if combined_similarity >= similarity_threshold:
                logger.info(
                    "Duplicate topic detected",
                    title=title,
                    existing_title=existing.topic_title,
                    similarity=combined_similarity,
                )
                return True

        return False

    async def select_topics_for_episode(
        self,
        podcast_id: int,
        episode_id: int,
        target_count: int = 3,
    ) -> list[Topic]:
        """
        Select topics for episode with manual topics taking precedence.

        Priority order:
        1. Manual topics (topic_source='manual')
        2. LLM-generated topics (topic_source='llm')
        3. Search-based topics (topic_source='search')

        Args:
            podcast_id: Podcast ID
            episode_id: Episode ID
            target_count: Number of topics to select

        Returns:
            List of selected Topic objects
        """
        logger.info(
            "Selecting topics for episode",
            podcast_id=podcast_id,
            episode_id=episode_id,
            target_count=target_count,
        )

        # Get active topics for this podcast, prioritizing by source
        # Manual > LLM > Search
        result = await self.db.execute(
            select(Topic)
            .where(Topic.podcast_id == podcast_id)
            .where(Topic.status == "active")
            .where(not Topic.is_used)
            .order_by(
                # Priority: manual=1, llm=2, search=3
                case(
                    (Topic.topic_source == "manual", 1),
                    (Topic.topic_source == "llm", 2),
                    (Topic.topic_source == "search", 3),
                    else_=4,
                ),
                Topic.created_date.desc(),
            )
            .limit(target_count)
        )

        selected_topics = result.scalars().all()

        logger.info(
            "Topics selected for episode",
            podcast_id=podcast_id,
            episode_id=episode_id,
            selected_count=len(selected_topics),
        )

        return list(selected_topics)

    async def cluster_topics(
        self, articles: list[tuple[RSSArticle, RSSArticleClassification]]
    ) -> list[dict]:
        """
        Cluster articles by topic similarity.

        For now, create one cluster per article to ensure we can discover
        multiple topics from multiple articles.

        Args:
            articles: List of (article, classification) tuples

        Returns:
            List of clusters with article groups
        """
        # Simple approach: One article per cluster
        # This ensures we generate distinct topics from each article
        clusters = []

        for idx, (article, classification) in enumerate(articles):
            # Extract key words from title for cluster naming
            title_words = article.title.split()
            # Use first meaningful word (>3 chars) as cluster key
            cluster_key = next((w for w in title_words if len(w) > 3), f"Topic_{idx}")

            cluster = {
                "cluster_key": cluster_key,
                "articles": [(article, classification)],
                "topic_title": cluster_key,  # Will be refined by LLM
                "topic_description": f"Discussion about {cluster_key}",
            }
            clusters.append(cluster)

        return clusters

    async def _call_llm_for_topics(
        self, cluster: dict, podcast_id: int, trace: Any | None = None
    ) -> dict:
        """
        Call LLM to generate topic from article cluster.

        Args:
            cluster: Cluster dictionary with articles
            podcast_id: Podcast ID to get LLM instructions from
            trace: Optional Langfuse trace for observability

        Returns:
            Dictionary with title and description
        """
        # Get LLM config for topic generation
        llm_config = await self.llm_selector.select_config(usage_context="topic_generation")

        if not llm_config:
            # Fallback to cluster-derived topic
            logger.warning("No LLM config found for topic generation, using fallback")
            return {
                "title": cluster["topic_title"],
                "description": cluster["topic_description"],
            }

        # F095: Get podcast LLM instructions
        podcast_llm_instructions = "N/A"
        podcast = await self.db.get(Podcast, podcast_id)
        if podcast and podcast.description_llm:
            podcast_llm_instructions = podcast.description_llm

        # Build prompt from cluster articles
        articles_text = "\n\n".join(
            [
                f"Title: {article.title}\nSummary: {article.content[:500]}"
                for article, _ in cluster["articles"][:3]
            ]
        )

        # DD-18: Load prompt from database using PromptTemplateService
        prompt = await self.prompt_service.get_prompt(
            template_name="topic_generation",
            variables={
                "articles_text": articles_text,
                "podcast_llm_instructions": podcast_llm_instructions,  # F095
            },
        )

        # Create Langfuse generation span for LLM call tracking
        generation = None
        if trace:
            try:
                generation = trace.generation(
                    name="topic_generation_llm_call",
                    model=llm_config.model_name,
                    input=prompt,
                    metadata={
                        "podcast_id": podcast_id,
                        "cluster_key": cluster.get("cluster_key", "unknown"),
                        "articles_count": len(cluster.get("articles", [])),
                        "provider": llm_config.provider_name,
                        "temperature": llm_config.temperature or 0.7,
                        "max_tokens": llm_config.max_tokens or 500,
                    },
                )
            except Exception as e:
                logger.warning("langfuse_generation_creation_failed", error=str(e))
                generation = None

        # Get LLM client
        llm_client = self._create_llm_client(llm_config)

        try:
            # Call LLM (same pattern as classification service)
            response = await llm_client.chat_completion(
                messages=[{"role": "user", "content": prompt}],
                temperature=llm_config.temperature or 0.7,
                max_tokens=llm_config.max_tokens or 500,
                response_format="json",
            )

            # Parse JSON response
            import json

            topic_data = json.loads(response["content"])

            # Extract token usage
            tokens_input = response.get("tokens_input", 0)
            tokens_output = response.get("tokens_output", 0)

            # Calculate cost
            cost_eur = (
                tokens_input * (llm_config.cost_per_1k_input_tokens or 0) / 1000
                + tokens_output * (llm_config.cost_per_1k_output_tokens or 0) / 1000
            )

            # Update Langfuse generation with output
            if generation:
                try:
                    generation.end(
                        output=topic_data,
                        usage={
                            "input": tokens_input,
                            "output": tokens_output,
                            "total": tokens_input + tokens_output,
                        },
                        metadata={
                            "cost_eur": cost_eur,
                            "topic_title": topic_data.get("title", ""),
                        },
                    )
                except Exception as e:
                    logger.warning("langfuse_generation_end_failed", error=str(e))

            return {
                "title": topic_data.get("title", cluster["topic_title"]),
                "description": topic_data.get("description", cluster["topic_description"]),
            }

        except Exception as e:
            logger.error("LLM call failed for topic generation", error=str(e))

            # Update Langfuse generation with error
            if generation:
                try:
                    generation.end(
                        output={"error": str(e)},
                        level="ERROR",
                        status_message=str(e),
                    )
                except Exception:
                    pass

            # Fallback to cluster-derived topic
            return {
                "title": cluster["topic_title"],
                "description": cluster["topic_description"],
            }

    async def discover_topics_without_articles(
        self,
        podcast_id: int,
        content_areas: list[str],
        topic_focus: str | None = None,
        target_count: int = 3,
    ) -> list[Topic]:
        """
        Discover topics using LLM without requiring articles.

        This method is used for "topics only" podcasts where the user wants
        discussion topics generated based on their interests (content areas
        and topic focus) rather than from news articles.

        The LLM generates original topics relevant to the user's interests
        while avoiding repetition of recent topics.

        Args:
            podcast_id: Podcast ID
            content_areas: List of content area names the user is interested in
            topic_focus: Optional specific topic focus from user
            target_count: Number of topics to discover

        Returns:
            List of discovered Topic objects
        """
        # Create Langfuse trace for the entire standalone discovery operation
        trace = None
        if self.langfuse:
            try:
                trace = self.langfuse.trace(
                    name="topic_discovery_standalone",
                    metadata={
                        "podcast_id": podcast_id,
                        "content_areas": content_areas,
                        "topic_focus": topic_focus,
                        "target_count": target_count,
                    },
                    tags=["topic_discovery", "standalone", f"podcast_{podcast_id}"],
                )
            except Exception as e:
                logger.warning("langfuse_trace_creation_failed", error=str(e))
                trace = None

        logger.info(
            "Starting standalone topic discovery",
            podcast_id=podcast_id,
            content_areas=content_areas,
            topic_focus=topic_focus,
            target_count=target_count,
        )

        # Get recent topics to avoid repetition
        recent_topics = await self._get_recent_topics(podcast_id, limit=10)
        recent_topic_titles = [t.topic_title for t in recent_topics]

        topics: list[Topic] = []
        for _i in range(target_count):
            # Include already-generated topics in this batch to avoid duplicates
            all_recent_titles = recent_topic_titles + [t.topic_title for t in topics]

            topic_data = await self._call_llm_for_standalone_topic(
                content_areas=content_areas,
                topic_focus=topic_focus,
                recent_topics=all_recent_titles,
                trace=trace,
            )

            # Check for duplicates
            is_dup = await self.is_duplicate_topic(
                podcast_id=podcast_id,
                title=topic_data["title"],
                similarity_threshold=0.8,
            )

            if not is_dup:
                topic = Topic(
                    podcast_id=podcast_id,
                    topic_title=topic_data["title"],
                    topic_description=topic_data["description"],
                    relevance_score=75,  # Default relevance score for LLM-generated topics
                    source_article_count=0,  # No articles for standalone topics
                    topic_source="llm",
                    status="active",
                    is_used=False,
                )
                self.db.add(topic)
                topics.append(topic)

        await self.db.commit()

        for topic in topics:
            await self.db.refresh(topic)

        # F086: Research each topic via Tavily web search (optional enhancement)
        from app.services.topic_research_service import TopicResearchService

        research_service = TopicResearchService(self.db)

        for topic in topics:
            try:
                await research_service.research_topic(topic.topic_id)
            except Exception as e:
                # Log but don't fail - research is enhancement, not requirement
                logger.warning(
                    "topic_research_failed",
                    topic_id=topic.topic_id,
                    error=str(e),
                )

        logger.info(
            "Standalone topic discovery completed",
            podcast_id=podcast_id,
            topics_discovered=len(topics),
        )

        return topics

    async def _get_recent_topics(
        self,
        podcast_id: int,
        limit: int = 10,
    ) -> list[Topic]:
        """
        Get recent topics for a podcast to avoid repetition.

        Args:
            podcast_id: Podcast ID
            limit: Maximum number of topics to return

        Returns:
            List of recent Topic objects
        """
        result = await self.db.execute(
            select(Topic)
            .where(Topic.podcast_id == podcast_id)
            .order_by(Topic.created_date.desc())
            .limit(limit)
        )
        return list(result.scalars().all())

    async def _call_llm_for_standalone_topic(
        self,
        content_areas: list[str],
        topic_focus: str | None,
        recent_topics: list[str],
        trace: Any | None = None,
    ) -> dict:
        """
        Call LLM to generate a topic based on user interests (without articles).

        Args:
            content_areas: List of content area names
            topic_focus: Optional specific focus area
            recent_topics: List of recent topic titles to avoid
            trace: Optional Langfuse trace for observability

        Returns:
            Dictionary with title and description
        """
        # Get LLM config for topic generation
        llm_config = await self.llm_selector.select_config(usage_context="topic_generation")

        if not llm_config:
            # Fallback to generic topic
            logger.warning("No LLM config found for topic generation, using fallback")
            return {
                "title": f"Discussion on {content_areas[0] if content_areas else 'General Topics'}",
                "description": "An engaging discussion on current trends and developments.",
            }

        # Build context for the prompt
        content_areas_text = (
            ", ".join(content_areas) if content_areas else "General interest topics"
        )
        topic_focus_text = topic_focus if topic_focus else "No specific focus"
        recent_topics_text = "\n".join(f"- {t}" for t in recent_topics) if recent_topics else "None"

        # DD-18: Load prompt from database using PromptTemplateService
        # Try standalone template first, fall back to inline prompt if not found
        try:
            prompt = await self.prompt_service.get_prompt(
                template_name="topic_generation_standalone",
                variables={
                    "content_areas": content_areas_text,
                    "topic_focus": topic_focus_text,
                    "recent_topics": recent_topics_text,
                },
            )
        except Exception:
            # Fallback to inline prompt if template not found
            prompt = f"""Generate a compelling podcast discussion topic based on the following interests.

User Interests (Content Areas): {content_areas_text}
Specific Focus: {topic_focus_text}

Recent Topics (DO NOT repeat or create topics too similar to these):
{recent_topics_text}

Generate a fresh, engaging topic that:
1. Is relevant to the user's interests and content areas
2. Is DIFFERENT from the recent topics listed above
3. Would make for an interesting podcast discussion
4. Is timely and relevant to current trends

Respond in JSON format:
{{
    "title": "Topic Title Here (5-10 words, engaging and specific)",
    "description": "Brief description here (1-2 sentences explaining what this topic covers)"
}}"""

        # Create Langfuse generation span for LLM call tracking
        generation = None
        if trace:
            try:
                generation = trace.generation(
                    name="topic_generation_standalone_llm_call",
                    model=llm_config.model_name,
                    input=prompt,
                    metadata={
                        "content_areas": content_areas,
                        "topic_focus": topic_focus,
                        "recent_topics_count": len(recent_topics),
                        "provider": llm_config.provider_name,
                        "temperature": llm_config.temperature or 0.7,
                        "max_tokens": llm_config.max_tokens or 500,
                    },
                )
            except Exception as e:
                logger.warning("langfuse_generation_creation_failed", error=str(e))
                generation = None

        # Get LLM client
        llm_client = self._create_llm_client(llm_config)

        try:
            # Call LLM
            response = await llm_client.chat_completion(
                messages=[{"role": "user", "content": prompt}],
                temperature=llm_config.temperature or 0.7,
                max_tokens=llm_config.max_tokens or 500,
                response_format="json",
            )

            # Parse JSON response
            import json

            topic_data = json.loads(response["content"])

            # Extract token usage
            tokens_input = response.get("tokens_input", 0)
            tokens_output = response.get("tokens_output", 0)

            # Calculate cost
            cost_eur = (
                tokens_input * (llm_config.cost_per_1k_input_tokens or 0) / 1000
                + tokens_output * (llm_config.cost_per_1k_output_tokens or 0) / 1000
            )

            # Update Langfuse generation with output
            if generation:
                try:
                    generation.end(
                        output=topic_data,
                        usage={
                            "input": tokens_input,
                            "output": tokens_output,
                            "total": tokens_input + tokens_output,
                        },
                        metadata={
                            "cost_eur": cost_eur,
                            "topic_title": topic_data.get("title", ""),
                        },
                    )
                except Exception as e:
                    logger.warning("langfuse_generation_end_failed", error=str(e))

            return {
                "title": topic_data.get("title", "Discussion Topic"),
                "description": topic_data.get("description", "An engaging discussion."),
            }

        except Exception as e:
            logger.error("LLM call failed for standalone topic generation", error=str(e))

            # Update Langfuse generation with error
            if generation:
                try:
                    generation.end(
                        output={"error": str(e)},
                        level="ERROR",
                        status_message=str(e),
                    )
                except Exception:
                    pass

            # Fallback to generic topic
            return {
                "title": f"Exploring {content_areas[0] if content_areas else 'Current Trends'}",
                "description": "A thought-provoking discussion on recent developments and insights.",
            }

    def _create_llm_client(self, config: LLMConfiguration) -> Any:
        """Create LLM client based on provider (same pattern as classification service)."""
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
