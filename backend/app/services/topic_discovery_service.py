"""
Topic Discovery Service

LLM-based topic discovery, clustering, and selection from classified articles.
"""

from typing import Any

import structlog
from sqlalchemy import case, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.langfuse_client import langfuse_client
from app.models.classification import RSSArticleClassification
from app.models.llm import LLMConfiguration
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
        # Log to Langfuse if enabled
        trace = langfuse_client.create_trace(
            name="topic_discovery",
            metadata={
                "podcast_id": podcast_id,
                "article_count": len(articles),
                "target_count": target_count,
            },
            tags=["topic_discovery", f"podcast_{podcast_id}"],
        )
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
        for i, cluster in enumerate(clusters[:target_count]):
            topic_data = await self._call_llm_for_topics(cluster)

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
            text = re.sub(r'[^\w\s]', ' ', text)
            words = text.split()
            # Remove common stop words
            stop_words = {'in', 'the', 'a', 'an', 'and', 'or', 'but', 'of', 'to', 'for'}
            return [word for word in words if word not in stop_words and len(word) > 1]

        def word_matches(word1: str, word2: str) -> bool:
            """Check if two words match (exact or stem match)."""
            if word1 == word2:
                return True
            # Simple stemming: remove common suffixes
            for suffix in ['s', 'es', 'ing', 'ed']:
                if word1.endswith(suffix) and word1[:-len(suffix)] == word2:
                    return True
                if word2.endswith(suffix) and word2[:-len(suffix)] == word1:
                    return True
            return False

        title_words = normalize_text(title)

        for existing in existing_topics:
            existing_words = normalize_text(existing.topic_title)

            # Calculate similarity with fuzzy matching (bidirectional)
            # Count how many words from title match words in existing
            title_matches = sum(
                1 for tw in title_words
                if any(word_matches(tw, ew) for ew in existing_words)
            )
            # Count how many words from existing match words in title
            existing_matches = sum(
                1 for ew in existing_words
                if any(word_matches(ew, tw) for tw in title_words)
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
            .where(Topic.is_used == False)
            .order_by(
                # Priority: manual=1, llm=2, search=3
                case(
                    (Topic.topic_source == "manual", 1),
                    (Topic.topic_source == "llm", 2),
                    (Topic.topic_source == "search", 3),
                    else_=4
                ),
                Topic.created_date.desc()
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

    async def _call_llm_for_topics(self, cluster: dict) -> dict:
        """
        Call LLM to generate topic from article cluster.

        Args:
            cluster: Cluster dictionary with articles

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
            variables={"articles_text": articles_text},
        )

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

            return {
                "title": topic_data.get("title", cluster["topic_title"]),
                "description": topic_data.get("description", cluster["topic_description"]),
            }

        except Exception as e:
            logger.error("LLM call failed for topic generation", error=str(e))
            # Fallback to cluster-derived topic
            return {
                "title": cluster["topic_title"],
                "description": cluster["topic_description"],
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
