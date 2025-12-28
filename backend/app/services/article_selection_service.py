"""
Article Selection Service with Composite Scoring

Selects articles for episodes based on:
- Relevance (confidence score from classification)
- Freshness (recent articles preferred)
- Diversity (varied topics)
- Deduplication (exclude already used articles)
"""

import time
from datetime import UTC, datetime, timedelta
from typing import Any

import structlog
from sqlalchemy import and_, exists, not_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.langfuse_client import langfuse_client
from app.core.metrics import (
    article_composite_score,
    article_diversity_score,
    article_freshness_score,
    article_relevance_score,
    article_selection_duration,
)
from app.models import EpisodeArticle, RSSArticle, RSSArticleClassification

logger = structlog.get_logger(__name__)


class ArticleSelectionService:
    """
    Select articles for episodes based on composite scoring algorithm

    Scoring Formula:
        composite_score = (relevance_score + freshness_score) * (1 - diversity_weight) +
                          diversity_score * diversity_weight

    Where:
        - relevance_score = confidence_score (0-100)
        - freshness_score = max(0, 100 - (age_hours / max_age_hours * 100))
        - diversity_score = (unique_topics / total_topics) * 100
    """

    def __init__(self, session: AsyncSession):
        self.session = session

    async def select_articles_for_episode(
        self,
        podcast_id: int,
        target_article_count: int,
        min_confidence_score: int = 75,
        max_age_days: int = 7,
        diversity_weight: float = 0.2,
    ) -> list[RSSArticleClassification]:
        """
        Select articles for episode with composite scoring

        Args:
            podcast_id: Podcast ID
            target_article_count: Number of articles to select
            min_confidence_score: Minimum classification confidence (0-100)
            max_age_days: Maximum article age in days
            diversity_weight: Weight for diversity score (0.0-1.0)

        Returns:
            List of RSSArticleClassification objects, ordered by composite score
        """
        # Metrics: Track duration
        start_time = time.time()

        cutoff_date = datetime.now(UTC) - timedelta(days=max_age_days)

        # Get classified articles excluding already used ones
        query = (
            select(RSSArticleClassification)
            .join(RSSArticle, RSSArticleClassification.article_id == RSSArticle.article_id)
            .where(
                and_(
                    RSSArticleClassification.podcast_id == podcast_id,
                    RSSArticleClassification.is_relevant,
                    RSSArticleClassification.confidence_score >= min_confidence_score,
                    RSSArticleClassification.status == "completed",
                    RSSArticle.published_date >= cutoff_date,
                    # Exclude articles already in episodes
                    not_(
                        exists(
                            select(1).where(
                                EpisodeArticle.article_id == RSSArticleClassification.article_id
                            )
                        )
                    ),
                )
            )
            .order_by(RSSArticle.published_date.desc())
            .limit(target_article_count * 2)  # Get more for scoring
        )

        result = await self.session.execute(query)
        candidates = list(result.scalars().all())

        if not candidates:
            logger.warning(
                "no_articles_available_for_selection",
                podcast_id=podcast_id,
                min_confidence=min_confidence_score,
                max_age_days=max_age_days,
            )
            return []

        # Score articles
        scored_articles: list[tuple[RSSArticleClassification, float]] = []
        selected_topics: set[str] = set()

        for article in candidates:
            score = await self._calculate_article_score(
                article=article,
                max_age_days=max_age_days,
                diversity_weight=diversity_weight,
                selected_topics=selected_topics,
            )
            scored_articles.append((article, score))

        # Sort by score and select top N
        scored_articles.sort(key=lambda x: x[1], reverse=True)
        selected: list[RSSArticleClassification] = []

        for article, _score in scored_articles:
            if len(selected) >= target_article_count:
                break

            # Update diversity scoring as we select articles
            selected.append(article)
            if hasattr(article, "extracted_topics") and article.extracted_topics:
                selected_topics.update(article.extracted_topics)

        # Metrics: Track duration
        duration = time.time() - start_time
        article_selection_duration.labels(podcast_id=str(podcast_id)).observe(duration)

        # Metrics: Track scores for selected articles
        for _article, score in scored_articles[: len(selected)]:
            article_composite_score.labels(podcast_id=str(podcast_id)).observe(score)

        # Langfuse: Log selection decision with full context
        selected_articles_data = []
        for article, score in scored_articles[: len(selected)]:
            selected_articles_data.append(
                {
                    "article_id": article.article_id,
                    "composite_score": round(score, 2),
                    "confidence_score": article.confidence_score,
                    "topics": getattr(article, "extracted_topics", []) or [],
                }
            )

        trace_id = langfuse_client.log_article_selection(
            podcast_id=podcast_id,
            selected_count=len(selected),
            candidate_count=len(candidates),
            selection_criteria={
                "min_confidence_score": min_confidence_score,
                "max_age_days": max_age_days,
                "diversity_weight": diversity_weight,
                "target_count": target_article_count,
            },
            selected_articles=selected_articles_data,
        )

        logger.info(
            "articles_selected_for_episode",
            podcast_id=podcast_id,
            selected_count=len(selected),
            requested_count=target_article_count,
            candidate_count=len(candidates),
            duration_seconds=round(duration, 3),
            langfuse_trace_id=trace_id,
        )

        return selected

    async def _calculate_article_score(
        self,
        article: RSSArticleClassification,
        max_age_days: int,
        diversity_weight: float,
        selected_topics: set[str],
    ) -> float:
        """
        Calculate composite score for article

        Returns:
            Composite score (typically 0-200 range)
        """
        # Relevance score (0-100)
        relevance_score = article.confidence_score or 0

        # Freshness score (0-100, decays with age)
        article_obj = await self.session.get(RSSArticle, article.article_id)
        if not article_obj:
            return 0.0

        age_hours = (datetime.now(UTC) - article_obj.published_date).total_seconds() / 3600
        max_age_hours = max_age_days * 24
        freshness_score = max(0, 100 - (age_hours / max_age_hours * 100))

        # Diversity score (0-100, higher for unique topics)
        # NOTE: extracted_topics feature not yet implemented in RSSArticleClassification model
        diversity_score: float = 0.0
        if hasattr(article, "extracted_topics") and article.extracted_topics:
            unique_topics = set(article.extracted_topics) - selected_topics
            diversity_score = (len(unique_topics) / len(article.extracted_topics)) * 100.0

        # Composite score
        composite = (relevance_score + freshness_score) * (
            1 - diversity_weight
        ) + diversity_score * diversity_weight

        # Metrics: Track individual score components
        podcast_id_str = str(article.podcast_id)
        article_relevance_score.labels(podcast_id=podcast_id_str).observe(relevance_score)
        article_freshness_score.labels(podcast_id=podcast_id_str).observe(freshness_score)
        article_diversity_score.labels(podcast_id=podcast_id_str).observe(diversity_score)

        return float(composite)

    def calculate_target_article_count(
        self, target_duration_minutes: int, avg_article_duration_minutes: float = 2.0
    ) -> int:
        """
        Calculate how many articles needed for target duration

        Args:
            target_duration_minutes: Target news segment duration
            avg_article_duration_minutes: Average time to read one article

        Returns:
            Estimated article count

        Default assumptions:
        - Average article: 300-500 words
        - Reading speed: 150-200 words/minute
        - Average duration per article: 2 minutes
        """
        count = round(target_duration_minutes / avg_article_duration_minutes)

        logger.info(
            "calculated_target_article_count",
            target_duration_minutes=target_duration_minutes,
            avg_article_duration_minutes=avg_article_duration_minutes,
            calculated_count=count,
        )

        return max(1, count)  # At least 1 article

    async def get_episode_articles(self, episode_id: int) -> list[RSSArticleClassification]:
        """Get articles associated with episode"""
        query = (
            select(RSSArticleClassification)
            .join(EpisodeArticle, RSSArticleClassification.article_id == EpisodeArticle.article_id)
            .where(EpisodeArticle.episode_id == episode_id)
        )

        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def select_articles(
        self,
        podcast_id: int,
        target_date: str | None = None,
        min_articles: int = 5,
        max_articles: int = 20,
        **kwargs: Any,
    ) -> list[RSSArticleClassification]:
        """
        Alias method for backward compatibility.

        Maps the old interface to select_articles_for_episode().

        Args:
            podcast_id: Podcast ID
            target_date: Target date (ignored, uses max_age_days instead)
            min_articles: Minimum articles to select
            max_articles: Maximum articles to select
            **kwargs: Additional arguments passed to select_articles_for_episode

        Returns:
            List of selected article classifications
        """
        # Use max_articles as target, with reasonable defaults
        target_count = max(min_articles, min(max_articles, 15))

        return await self.select_articles_for_episode(
            podcast_id=podcast_id, target_article_count=target_count, **kwargs
        )
